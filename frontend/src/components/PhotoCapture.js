import React, { useState, useRef, useCallback } from 'react';
import { Button } from './ui/button';
import { Card, CardContent } from './ui/card';
import { Alert, AlertDescription } from './ui/alert';
import { Camera, Upload, X, RotateCcw, Check, Loader2 } from 'lucide-react';

const PhotoCapture = ({ onPhotoCapture, existingPhoto, disabled }) => {
  const [mode, setMode] = useState(null); // 'camera' | 'upload' | null
  const [stream, setStream] = useState(null);
  const [capturedImage, setCapturedImage] = useState(existingPhoto || null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const fileInputRef = useRef(null);

  const startCamera = async () => {
    setError('');
    setLoading(true);
    try {
      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'user', width: { ideal: 640 }, height: { ideal: 480 } }
      });
      setStream(mediaStream);
      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
      }
      setMode('camera');
    } catch (err) {
      console.error('Camera access error:', err);
      if (err.name === 'NotAllowedError') {
        setError('Camera access denied. Please allow camera access or use file upload instead.');
      } else if (err.name === 'NotFoundError') {
        setError('No camera found. Please use file upload instead.');
      } else {
        setError('Failed to access camera. Please use file upload instead.');
      }
    } finally {
      setLoading(false);
    }
  };

  const stopCamera = useCallback(() => {
    if (stream) {
      stream.getTracks().forEach(track => track.stop());
      setStream(null);
    }
    setMode(null);
  }, [stream]);

  const capturePhoto = () => {
    if (!videoRef.current || !canvasRef.current) return;
    
    const video = videoRef.current;
    const canvas = canvasRef.current;
    const context = canvas.getContext('2d');
    
    // Set canvas dimensions to match video
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    
    // Draw the video frame to canvas
    context.drawImage(video, 0, 0, canvas.width, canvas.height);
    
    // Convert to blob
    canvas.toBlob((blob) => {
      if (blob) {
        const file = new File([blob], 'photo.jpg', { type: 'image/jpeg' });
        const previewUrl = URL.createObjectURL(blob);
        setCapturedImage(previewUrl);
        stopCamera();
        onPhotoCapture(file, previewUrl);
      }
    }, 'image/jpeg', 0.9);
  };

  const handleFileUpload = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    
    setError('');
    
    // Validate file type
    if (!['image/jpeg', 'image/jpg', 'image/png'].includes(file.type)) {
      setError('Invalid file type. Only JPG and PNG are allowed.');
      return;
    }
    
    // Validate file size (2MB)
    if (file.size > 2 * 1024 * 1024) {
      setError('Photo size exceeds 2MB limit.');
      return;
    }
    
    // Create preview
    const previewUrl = URL.createObjectURL(file);
    setCapturedImage(previewUrl);
    setMode(null);
    onPhotoCapture(file, previewUrl);
  };

  const resetPhoto = () => {
    if (capturedImage && !existingPhoto) {
      URL.revokeObjectURL(capturedImage);
    }
    setCapturedImage(null);
    setMode(null);
    onPhotoCapture(null, null);
  };

  const openFileDialog = () => {
    setMode('upload');
    fileInputRef.current?.click();
  };

  // Cleanup on unmount
  React.useEffect(() => {
    return () => {
      if (stream) {
        stream.getTracks().forEach(track => track.stop());
      }
    };
  }, [stream]);

  return (
    <div className="space-y-4" data-testid="photo-capture">
      {error && (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {/* Show captured/uploaded photo */}
      {capturedImage && !mode && (
        <Card className="border-green-200 bg-green-50">
          <CardContent className="p-4">
            <div className="flex items-center gap-4">
              <div className="w-24 h-32 rounded-lg overflow-hidden border-2 border-green-500 bg-white">
                <img 
                  src={capturedImage} 
                  alt="Candidate" 
                  className="w-full h-full object-cover"
                  data-testid="photo-preview"
                />
              </div>
              <div className="flex-1">
                <div className="flex items-center gap-2 text-green-700 mb-2">
                  <Check className="h-5 w-5" />
                  <span className="font-semibold">Photo Uploaded</span>
                </div>
                <p className="text-sm text-green-600 mb-3">
                  This photo will appear on your Hall Ticket.
                </p>
                {!disabled && (
                  <Button 
                    variant="outline" 
                    size="sm" 
                    onClick={resetPhoto}
                    className="border-green-600 text-green-700 hover:bg-green-100"
                  >
                    <RotateCcw className="h-4 w-4 mr-2" />
                    Change Photo
                  </Button>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Camera view */}
      {mode === 'camera' && (
        <Card>
          <CardContent className="p-4">
            <div className="relative">
              <video 
                ref={videoRef} 
                autoPlay 
                playsInline 
                muted
                className="w-full max-w-md mx-auto rounded-lg bg-black"
                data-testid="camera-video"
              />
              <canvas ref={canvasRef} className="hidden" />
            </div>
            <div className="flex justify-center gap-4 mt-4">
              <Button onClick={capturePhoto} className="bg-primary-900 hover:bg-primary-800">
                <Camera className="h-4 w-4 mr-2" />
                Capture
              </Button>
              <Button variant="outline" onClick={stopCamera}>
                <X className="h-4 w-4 mr-2" />
                Cancel
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Selection buttons */}
      {!capturedImage && !mode && !disabled && (
        <div className="grid grid-cols-2 gap-4">
          <Button 
            variant="outline" 
            onClick={startCamera}
            disabled={loading}
            className="h-24 flex-col gap-2"
            data-testid="btn-camera"
          >
            {loading ? (
              <Loader2 className="h-8 w-8 animate-spin" />
            ) : (
              <Camera className="h-8 w-8" />
            )}
            <span>Take Photo</span>
          </Button>
          <Button 
            variant="outline" 
            onClick={openFileDialog}
            className="h-24 flex-col gap-2"
            data-testid="btn-upload"
          >
            <Upload className="h-8 w-8" />
            <span>Upload Photo</span>
          </Button>
        </div>
      )}

      {/* Hidden file input */}
      <input
        ref={fileInputRef}
        type="file"
        accept="image/jpeg,image/jpg,image/png"
        onChange={handleFileUpload}
        className="hidden"
        data-testid="photo-file-input"
      />

      {/* Photo guidelines */}
      {!capturedImage && (
        <div className="text-sm text-neutral-500 space-y-1">
          <p className="font-semibold">Photo Requirements:</p>
          <ul className="list-disc list-inside space-y-1">
            <li>Recent passport-size photograph</li>
            <li>Plain white or light background</li>
            <li>Face clearly visible, no sunglasses</li>
            <li>JPG or PNG format, max 2MB</li>
          </ul>
        </div>
      )}
    </div>
  );
};

export default PhotoCapture;
