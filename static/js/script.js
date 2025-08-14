document.addEventListener("DOMContentLoaded", function () {
  const video = document.getElementById("webcam");
  const canvas = document.getElementById("camera-canvas");
  const context = canvas.getContext("2d");
  const saveBtn = document.getElementById("save-btn");
  const undoBtn = document.getElementById("undo-btn");
  const redoBtn = document.getElementById("redo-btn");
  const clearBtn = document.getElementById("clear-btn");

  let isProcessing = false;
  let latestCanvas = null;

  // Set up webcam
  async function setupWebcam() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: 1280,
          height: 720,
          facingMode: "user",
        },
      });
      video.srcObject = stream;

      // Wait for video to be ready
      return new Promise((resolve) => {
        video.onloadedmetadata = () => {
          video.play();
          resolve();
        };
      });
    } catch (error) {
      console.error("Error accessing webcam:", error);
      alert("Could not access the webcam. Please check your permissions.");
    }
  }

  // Process a single frame
  async function processFrame() {
    if (isProcessing || !video.readyState) return;

    isProcessing = true;

    // Draw the current video frame on a temporary canvas
    const tempCanvas = document.createElement("canvas");
    tempCanvas.width = video.videoWidth;
    tempCanvas.height = video.videoHeight;
    const tempCtx = tempCanvas.getContext("2d");
    tempCtx.drawImage(video, 0, 0);

    // Get the image data as base64
    const imageDataUrl = tempCanvas.toDataURL("image/jpeg", 0.8);

    try {
      // Send to server for processing
      const response = await fetch("/process_frame", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ frame: imageDataUrl }),
      });

      if (!response.ok) {
        throw new Error("Network response was not ok");
      }

      const data = await response.json();

      // Load the processed image
      const processedImage = new Image();
      processedImage.onload = function () {
        context.drawImage(processedImage, 0, 0, canvas.width, canvas.height);
        isProcessing = false;
      };
      processedImage.src = data.processed_frame;

      // Store the latest canvas data
      latestCanvas = data.canvas;
    } catch (error) {
      console.error("Error processing frame:", error);
      isProcessing = false;
    }
  }

  // Start the continuous processing
  async function startProcessing() {
    await setupWebcam();

    // Process frames in a loop
    function processLoop() {
      processFrame().then(() => {
        requestAnimationFrame(processLoop);
      });
    }

    processLoop();
  }

  // Initialize if on the drawing page
  if (canvas) {
    startProcessing();

    // Event listeners for buttons
    saveBtn.addEventListener("click", async function () {
      if (!latestCanvas) return;

      try {
        const response = await fetch("/save_drawing", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ drawing: latestCanvas }),
        });

        if (!response.ok) {
          throw new Error("Failed to save drawing");
        }

        const data = await response.json();
        alert("Drawing saved successfully!");
      } catch (error) {
        console.error("Error saving drawing:", error);
        alert("Failed to save drawing. Please try again.");
      }
    });

    undoBtn.addEventListener("click", async function () {
      try {
        await fetch("/undo", { method: "POST" });
      } catch (error) {
        console.error("Error undoing action:", error);
      }
    });

    redoBtn.addEventListener("click", async function () {
      try {
        await fetch("/redo", { method: "POST" });
      } catch (error) {
        console.error("Error redoing action:", error);
      }
    });

    clearBtn.addEventListener("click", async function () {
      try {
        await fetch("/clear", { method: "POST" });
      } catch (error) {
        console.error("Error clearing canvas:", error);
      }
    });
  }
});
