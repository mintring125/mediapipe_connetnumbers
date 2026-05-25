// MediaPipe Tasks-Vision Wrapper for Nose and Hand Tracking
import {
  FilesetResolver,
  FaceLandmarker,
  HandLandmarker
} from "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.8/vision_bundle.mjs";

export class Tracker {
  constructor(smoothing = 0.35) {
    this.smoothing = smoothing;
    this.faceLandmarker = null;
    this.handLandmarker = null;
    
    this.lastNose = null; // { x, y }
    this.lastLeftHand = null; // { x, y }
    this.lastRightHand = null; // { x, y }
    
    this.stream = null;
  }

  async initialize(onProgress) {
    onProgress("로딩 패키지 해석 중... (3/4)");
    const vision = await FilesetResolver.forVisionTasks(
      "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.8/wasm"
    );

    onProgress("코 추적 모델 불러오는 중... (3/4)");
    this.faceLandmarker = await FaceLandmarker.createFromOptions(vision, {
      baseOptions: {
        modelAssetPath: `https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task`,
        delegate: "GPU"
      },
      runningMode: "VIDEO",
      outputFaceBlendshapes: false,
      outputFacialTransformationMatrixes: false,
      numFaces: 1
    });

    onProgress("양손 추적 모델 불러오는 중... (3/4)");
    this.handLandmarker = await HandLandmarker.createFromOptions(vision, {
      baseOptions: {
        modelAssetPath: `https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task`,
        delegate: "GPU"
      },
      runningMode: "VIDEO",
      numHands: 2
    });
  }

  async startCamera(videoElement) {
    if (this.stream) {
      return this.stream;
    }
    const constraints = {
      video: {
        width: { ideal: 640 },
        height: { ideal: 480 },
        facingMode: "user"
      },
      audio: false
    };
    
    try {
      this.stream = await navigator.mediaDevices.getUserMedia(constraints);
      videoElement.srcObject = this.stream;
      await videoElement.play();
      return this.stream;
    } catch (err) {
      console.error("Camera access error:", err);
      throw new Error("카메라 접근에 실패했습니다. 카메라 권한을 확인해주세요.");
    }
  }

  stopCamera() {
    if (this.stream) {
      this.stream.getTracks().forEach(track => track.stop());
      this.stream = null;
    }
  }

  reset() {
    this.lastNose = null;
    this.lastLeftHand = null;
    this.lastRightHand = null;
  }

  /**
   * trackNose: returns { position: {x, y}, visible: boolean }
   * Coordinates are normalized 0..1.
   * Mirror mode is assumed: MediaPipe coordinates are already in mirrored frame (since webcam is mirrored).
   * Wait, the webcam image is usually NOT mirrored by the browser, but we want it mirrored for natural interaction.
   * MediaPipe output is coordinates on the original frame (not mirrored).
   * If the frame is mirrored, x coordinate should be flipped horizontally: x = 1.0 - x.
   * In Pygame version, OpenCV displays mirrored frame but MediaPipe processes that frame.
   * Let's check how coordinates are mapped. If webcam is drawn mirrored, we must process the mirrored image or flip coordinates: x = 1.0 - x.
   * Yes! For natural mirror-like experience, we draw the video mirrored on the screen, and we flip the tracked x coordinate (x = 1.0 - x).
   */
  trackNose(videoElement, timestamp) {
    if (!this.faceLandmarker || videoElement.readyState < 2) {
      return { position: this.lastNose, visible: false };
    }

    const results = this.faceLandmarker.detectForVideo(videoElement, timestamp);
    if (!results.faceLandmarks || results.faceLandmarks.length === 0) {
      return { position: this.lastNose, visible: false };
    }

    const landmarks = results.faceLandmarks[0];
    // Nose tip index in MediaPipe FaceMesh is 1
    const nose = landmarks[1];
    
    // Mirror coordinates: x = 1.0 - x
    const rawX = 1.0 - nose.x;
    const rawY = nose.y;

    const x = Math.max(0.0, Math.min(1.0, rawX));
    const y = Math.max(0.0, Math.min(1.0, rawY));

    if (!this.lastNose) {
      this.lastNose = { x, y };
    } else {
      const a = this.smoothing;
      this.lastNose = {
        x: this.lastNose.x * (1 - a) + x * a,
        y: this.lastNose.y * (1 - a) + y * a
      };
    }

    return { position: this.lastNose, visible: true };
  }

  /**
   * trackHands: returns { positions: [ { x, y, side: 'left'|'right' }, ... ], visible: boolean }
   */
  trackHands(videoElement, timestamp) {
    if (!this.handLandmarker || videoElement.readyState < 2) {
      const res = [];
      if (this.lastLeftHand) res.push({ ...this.lastLeftHand, side: 'left' });
      if (this.lastRightHand) res.push({ ...this.lastRightHand, side: 'right' });
      return { positions: res, visible: false };
    }

    const results = this.handLandmarker.detectForVideo(videoElement, timestamp);
    if (!results.landmarks || results.landmarks.length === 0) {
      const res = [];
      if (this.lastLeftHand) res.push({ ...this.lastLeftHand, side: 'left' });
      if (this.lastRightHand) res.push({ ...this.lastRightHand, side: 'right' });
      return { positions: res, visible: false };
    }

    let detectedLeft = null;
    let detectedRight = null;

    for (let i = 0; i < results.landmarks.length; i++) {
      const landmarks = results.landmarks[i];
      const category = results.handedness[i][0];
      const label = category.categoryName || category.label || "";
      
      // Since video is mirrored, flip handedness:
      const displaySide = label === "Left" ? "right" : "left";
      
      // Index finger tip index is 8
      const tip = landmarks[8];
      const rawX = 1.0 - tip.x; // mirror mapping
      const rawY = tip.y;
      
      const x = Math.max(0.0, Math.min(1.0, rawX));
      const y = Math.max(0.0, Math.min(1.0, rawY));

      if (displaySide === "left") {
        detectedLeft = { x, y };
      } else {
        detectedRight = { x, y };
      }
    }

    const res = [];
    const a = this.smoothing;

    if (detectedLeft) {
      if (!this.lastLeftHand) {
        this.lastLeftHand = detectedLeft;
      } else {
        this.lastLeftHand = {
          x: this.lastLeftHand.x * (1 - a) + detectedLeft.x * a,
          y: this.lastLeftHand.y * (1 - a) + detectedLeft.y * a
        };
      }
      res.push({ ...this.lastLeftHand, side: 'left' });
    } else {
      this.lastLeftHand = null;
    }

    if (detectedRight) {
      if (!this.lastRightHand) {
        this.lastRightHand = detectedRight;
      } else {
        this.lastRightHand = {
          x: this.lastRightHand.x * (1 - a) + detectedRight.x * a,
          y: this.lastRightHand.y * (1 - a) + detectedRight.y * a
        };
      }
      res.push({ ...this.lastRightHand, side: 'right' });
    } else {
      this.lastRightHand = null;
    }

    return { positions: res, visible: res.length > 0 };
  }
}
