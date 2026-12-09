"use client";

import { useEffect, useRef, useState, type ChangeEvent, type FormEvent, type KeyboardEvent } from "react";

export type ProductSearchProps = {
  onTextSearch?: (query: string) => void;
  onImageSearch?: (image: File) => void;
};

type SearchMode = "text" | "image";

const MAX_IMAGE_SIZE = 10 * 1024 * 1024;
const ACCEPTED_IMAGE_TYPES = new Set(["image/jpeg", "image/png", "image/webp", "image/gif"]);

export default function ProductSearch({ onTextSearch, onImageSearch }: ProductSearchProps) {
  const [mode, setMode] = useState<SearchMode>("text");
  const [query, setQuery] = useState("");
  const [image, setImage] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cameraOpen, setCameraOpen] = useState(false);
  const [cameraStream, setCameraStream] = useState<MediaStream | null>(null);
  const [cameraLoading, setCameraLoading] = useState(false);
  const uploadInputRef = useRef<HTMLInputElement>(null);
  const textTabRef = useRef<HTMLButtonElement>(null);
  const imageTabRef = useRef<HTMLButtonElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const cameraStreamRef = useRef<MediaStream | null>(null);
  const cameraRequestIdRef = useRef(0);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  useEffect(() => {
    const video = videoRef.current;
    if (!cameraOpen || !cameraStream || !video) return;

    video.srcObject = cameraStream;
    return () => {
      video.srcObject = null;
    };
  }, [cameraOpen, cameraStream]);

  useEffect(() => {
    return () => {
      cameraRequestIdRef.current += 1;
      cameraStreamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  function setSelectedImage(file: File) {
    if (!ACCEPTED_IMAGE_TYPES.has(file.type)) {
      setError("Choose a JPEG, PNG, WebP, or GIF image.");
      return;
    }
    if (file.size > MAX_IMAGE_SIZE) {
      setError("That image is too large. Choose an image smaller than 10 MB.");
      return;
    }

    setError(null);
    setImage(file);
    setPreviewUrl(URL.createObjectURL(file));
  }

  function handleUpload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.currentTarget.files?.[0];
    if (file) setSelectedImage(file);
    event.currentTarget.value = "";
  }

  function removeImage() {
    setImage(null);
    setPreviewUrl(null);
    setError(null);
  }

  async function openCamera() {
    setError(null);
    setCameraLoading(true);
    setCameraOpen(true);
    const requestId = ++cameraRequestIdRef.current;

    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraLoading(false);
      setCameraOpen(false);
      setError("Camera access is not available in this browser. You can upload an image instead.");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: { facingMode: { ideal: "environment" } },
      });

      if (requestId !== cameraRequestIdRef.current) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }

      cameraStreamRef.current = stream;
      setCameraStream(stream);
      setCameraLoading(false);
    } catch (cameraError) {
      if (requestId !== cameraRequestIdRef.current) return;
      setCameraLoading(false);
      setCameraOpen(false);
      const name = cameraError instanceof DOMException ? cameraError.name : "";
      if (name === "NotAllowedError" || name === "SecurityError") {
        setError("Camera permission was denied. Allow camera access in your browser settings or upload an image.");
      } else if (name === "NotFoundError" || name === "OverconstrainedError") {
        setError("No compatible camera was found. You can upload an image instead.");
      } else {
        setError("The camera could not be opened. Check your camera connection or upload an image.");
      }
    }
  }

  function closeCamera() {
    cameraRequestIdRef.current += 1;
    cameraStreamRef.current?.getTracks().forEach((track) => track.stop());
    cameraStreamRef.current = null;
    setCameraStream(null);
    setCameraLoading(false);
    setCameraOpen(false);
  }

  function captureImage() {
    const video = videoRef.current;
    if (!video || video.videoWidth === 0 || video.videoHeight === 0) {
      setError("The camera image is not ready yet. Please try again.");
      return;
    }

    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const context = canvas.getContext("2d");
    if (!context) {
      setError("The image could not be captured. Please upload an image instead.");
      return;
    }

    context.drawImage(video, 0, 0);
    canvas.toBlob((blob) => {
      if (!blob) {
        setError("The image could not be captured. Please try again.");
        return;
      }
      setSelectedImage(new File([blob], `camera-capture-${Date.now()}.jpg`, { type: "image/jpeg" }));
      closeCamera();
    }, "image/jpeg", 0.92);
  }

  function handleTextSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedQuery = query.trim();
    if (trimmedQuery) onTextSearch?.(trimmedQuery);
  }

  function handleImageSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (image) onImageSearch?.(image);
  }

  function changeMode(nextMode: SearchMode) {
    if (nextMode !== "image" && cameraOpen) closeCamera();
    setMode(nextMode);
    setError(null);
  }

  function handleTabKeyDown(event: KeyboardEvent<HTMLButtonElement>, currentMode: SearchMode) {
    let nextMode: SearchMode | null = null;
    if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      nextMode = currentMode === "text" ? "image" : "text";
    } else if (event.key === "Home") {
      nextMode = "text";
    } else if (event.key === "End") {
      nextMode = "image";
    }
    if (!nextMode) return;

    event.preventDefault();
    changeMode(nextMode);
    (nextMode === "text" ? textTabRef : imageTabRef).current?.focus();
  }

  return (
    <section className="product-search" aria-label="Product search options">
      <div className="search-tabs" role="tablist" aria-label="Choose a search method">
        <button
          ref={textTabRef}
          id="text-search-tab"
          className={`search-tab${mode === "text" ? " active" : ""}`}
          type="button"
          role="tab"
          tabIndex={mode === "text" ? 0 : -1}
          aria-selected={mode === "text"}
          aria-controls="text-search-panel"
          onClick={() => changeMode("text")}
          onKeyDown={(event) => handleTabKeyDown(event, "text")}
        >
          Search with text
        </button>
        <button
          ref={imageTabRef}
          id="image-search-tab"
          className={`search-tab${mode === "image" ? " active" : ""}`}
          type="button"
          role="tab"
          tabIndex={mode === "image" ? 0 : -1}
          aria-selected={mode === "image"}
          aria-controls="image-search-panel"
          onClick={() => changeMode("image")}
          onKeyDown={(event) => handleTabKeyDown(event, "image")}
        >
          Search with image
        </button>
      </div>

      {mode === "text" ? (
        <div id="text-search-panel" role="tabpanel" aria-labelledby="text-search-tab">
          <form className="search" aria-label="Search by clothing description" onSubmit={handleTextSubmit}>
            <input
              name="query"
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="e.g. Oversized beige linen shirt"
              aria-label="Describe a clothing item"
            />
            <button type="submit" disabled={!query.trim()}>
              Search
            </button>
          </form>
        </div>
      ) : (
        <div id="image-search-panel" role="tabpanel" aria-labelledby="image-search-tab">
          <form className="image-search-form" aria-label="Search by image" onSubmit={handleImageSubmit}>
            <input
              ref={uploadInputRef}
              className="visually-hidden"
              type="file"
              accept="image/jpeg,image/png,image/webp,image/gif"
              aria-label="Choose an image from your device"
              tabIndex={-1}
              onChange={handleUpload}
            />

            {cameraOpen ? (
              <div className="camera-panel" role="region" aria-label="Take a picture">
                {cameraLoading ? (
                  <p className="camera-status" role="status">Waiting for camera permission…</p>
                ) : (
                  <video ref={videoRef} className="camera-preview" autoPlay playsInline muted />
                )}
                <div className="image-actions">
                  <button className="secondary-button" type="button" onClick={closeCamera}>
                    Cancel
                  </button>
                  <button type="button" onClick={captureImage} disabled={cameraLoading}>
                    Capture
                  </button>
                </div>
              </div>
            ) : image && previewUrl ? (
              <div className="image-preview-card">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img className="image-preview" src={previewUrl} alt={`Selected image: ${image.name}`} />
                <div className="image-preview-details">
                  <span className="image-name">{image.name}</span>
                  <div className="image-actions">
                    <button className="secondary-button" type="button" onClick={() => uploadInputRef.current?.click()}>
                      Replace image
                    </button>
                    <button className="text-button" type="button" onClick={removeImage}>
                      Remove
                    </button>
                  </div>
                </div>
              </div>
            ) : (
              <div className="image-upload-card">
                <div className="upload-symbol" aria-hidden="true">+</div>
                <p className="upload-title">Add a photo of what you&apos;re looking for</p>
                <p className="upload-hint">JPEG, PNG, WebP, or GIF · up to 10 MB</p>
                <div className="image-actions">
                  <button className="secondary-button" type="button" onClick={() => uploadInputRef.current?.click()}>
                    Upload image
                  </button>
                  <button className="secondary-button" type="button" onClick={openCamera}>
                    Use camera
                  </button>
                </div>
              </div>
            )}

            {error && <p className="search-error" role="alert">{error}</p>}
            {!cameraOpen && (
              <button className="image-search-submit" type="submit" disabled={!image}>
                Search
              </button>
            )}
          </form>
        </div>
      )}
    </section>
  );
}
