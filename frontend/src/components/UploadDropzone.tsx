import { useCallback, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Upload,
  ImageIcon,
  X,
  AlertCircle,
  Loader2,
  Camera,
  RotateCcw,
  CheckCircle2,
  AlertTriangle,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useAnalyzeImage } from '@/hooks/useAnalyzeImage';
import { useUploadImage } from '@/hooks/useUploadImage';
import { QualityChecklist } from '@/components/QualityChecklist';
import { formatBytes } from '@/lib/format';
import { sniffImageType, MAX_UPLOAD_BYTES, ACCEPTED_EXT, ACCEPTED_TYPES } from '@/lib/magic';
import { cn } from '@/lib/utils';
import type { MealType, QualityReport } from '@/types';

type Step = 'select' | 'checked';

function defaultMealSlotForNow(): MealType {
  const hr = new Date().getHours();
  if (hr < 11) return 'breakfast';
  if (hr < 16) return 'lunch';
  if (hr < 19) return 'snacks';
  return 'dinner';
}

export function UploadDropzone() {
  const navigate = useNavigate();

  const analyzeImageMutation = useAnalyzeImage();
  const uploadImageMutation = useUploadImage();

  const inputRef = useRef<HTMLInputElement>(null);
  const cameraInputRef = useRef<HTMLInputElement>(null);

  const [step, setStep] = useState<Step>('select');
  const [preview, setPreview] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [report, setReport] = useState<QualityReport | null>(null);
  const [acknowledged, setAcknowledged] = useState(false);
  const [mealType, setMealType] = useState<MealType>(defaultMealSlotForNow);
  const [loggedDate, setLoggedDate] = useState<string>(() =>
    new Date().toISOString().slice(0, 10)
  );

  const reset = useCallback(() => {
    setStep('select');
    setPreview(null);
    setSelectedFile(null);
    setValidationError(null);
    setDragging(false);
    setReport(null);
    setAcknowledged(false);
    analyzeImageMutation.reset();
    uploadImageMutation.reset();
  }, [analyzeImageMutation, uploadImageMutation]);

  const handleFile = useCallback(async (file: File) => {
    setValidationError(null);

    // Extension / MIME check
    const typeOk = (ACCEPTED_TYPES as readonly string[]).includes(file.type);
    if (!typeOk) {
      setValidationError(
        `Unsupported file type "${file.type}". Please upload a JPEG, PNG, or WebP image.`
      );
      return;
    }

    // Size check
    if (file.size > MAX_UPLOAD_BYTES) {
      setValidationError(
        `File is too large (${formatBytes(file.size)}). Maximum size is 10 MB.`
      );
      return;
    }

    // Magic-byte sniff
    const sniffed = await sniffImageType(file);
    if (sniffed === null) {
      setValidationError(
        'Could not verify file format. The file may be corrupted or not a real image.'
      );
      return;
    }
    if (sniffed !== file.type && !(file.type === 'image/jpg' && sniffed === 'image/jpeg')) {
      setValidationError(
        `File content does not match its extension (detected: ${sniffed}). Please use the original file.`
      );
      return;
    }

    setSelectedFile(file);
    setReport(null);
    setAcknowledged(false);
    setStep('select'); // keep on select until they click Check Quality

    const reader = new FileReader();
    reader.onloadend = () => setPreview(reader.result as string);
    reader.readAsDataURL(file);
  }, []);

  const onDrop = useCallback(
    (e: React.DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      setDragging(false);
      const file = e.dataTransfer.files[0];
      if (file) void handleFile(file);
    },
    [handleFile]
  );

  const onInputChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) void handleFile(file);
      e.target.value = '';
    },
    [handleFile]
  );

  const handleCheckQuality = useCallback(async () => {
    if (!selectedFile) return;
    try {
      const result = await analyzeImageMutation.mutateAsync(selectedFile);
      setReport(result);
      setStep('checked');
    } catch {
      // toast already fired by hook's onError
    }
  }, [selectedFile, analyzeImageMutation]);

  const handleSave = useCallback(
    async (ack: boolean) => {
      if (!selectedFile) return;
      try {
        const record = await uploadImageMutation.mutateAsync({
          file: selectedFile,
          acknowledged: ack,
          meal_type: mealType,
          logged_date: loggedDate,
        });
        navigate(`/images/${record.id}`);
      } catch {
        // toast already fired by hook's onError
      }
    },
    [selectedFile, mealType, loggedDate, uploadImageMutation, navigate]
  );

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent<HTMLDivElement>) => {
      if ((e.key === 'Enter' || e.key === ' ') && !preview && step === 'select') {
        e.preventDefault();
        inputRef.current?.click();
      }
    },
    [preview, step]
  );

  const isAnalyzePending = analyzeImageMutation.isPending;
  const isUploadPending = uploadImageMutation.isPending;
  const isBusy = isAnalyzePending || isUploadPending;

  // ── Step A: file selection ──────────────────────────────────────────────────
  if (step === 'select') {
    return (
      <div className="space-y-4">
        {/* Drop zone */}
        <div
          role="button"
          tabIndex={0}
          aria-label="Upload meal image — click or drag and drop"
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          onClick={() => !preview && !isBusy && inputRef.current?.click()}
          onKeyDown={handleKeyDown}
          className={cn(
            'relative rounded-2xl border-2 border-dashed transition-all duration-200',
            dragging
              ? 'border-primary bg-primary/5 scale-[1.01]'
              : preview
              ? 'border-primary/40 bg-white cursor-default'
              : 'border-border bg-white hover:border-primary/60 hover:bg-primary/5 cursor-pointer'
          )}
        >
          {preview && selectedFile ? (
            <div className="p-4">
              <div className="relative rounded-xl overflow-hidden bg-muted max-h-72 flex items-center justify-center">
                <img
                  src={preview}
                  alt="Selected meal"
                  className="max-h-72 max-w-full object-contain"
                />
                {!isBusy && (
                  <button
                    type="button"
                    onClick={(e) => { e.stopPropagation(); reset(); }}
                    aria-label="Remove selected image"
                    className="absolute top-2 right-2 bg-black/50 hover:bg-black/70 text-white rounded-full p-1 transition-colors"
                  >
                    <X className="w-4 h-4" aria-hidden="true" />
                  </button>
                )}
              </div>
              <div className="mt-3 flex items-center gap-3 text-sm text-muted-foreground">
                <ImageIcon className="w-4 h-4 shrink-0 text-primary" aria-hidden="true" />
                <span className="truncate font-medium text-foreground">{selectedFile.name}</span>
                <span className="shrink-0">{formatBytes(selectedFile.size)}</span>
              </div>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center gap-3 py-14 px-6 text-center">
              <div className="w-14 h-14 rounded-2xl bg-primary/10 flex items-center justify-center">
                <Upload className="w-7 h-7 text-primary" aria-hidden="true" />
              </div>
              <div>
                <p className="font-semibold text-foreground">Drop your meal photo here</p>
                <p className="text-sm text-muted-foreground mt-1">or use the buttons below</p>
              </div>
              <p className="text-xs text-muted-foreground">JPEG · PNG · WebP · up to 10 MB</p>
            </div>
          )}
        </div>

        {/* Hidden file inputs */}
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPTED_EXT}
          className="sr-only"
          aria-hidden="true"
          onChange={onInputChange}
        />
        <input
          ref={cameraInputRef}
          type="file"
          accept="image/*"
          capture="environment"
          className="sr-only"
          aria-hidden="true"
          onChange={onInputChange}
        />

        {/* Validation error */}
        {validationError && (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-lg bg-destructive/10 border border-destructive/30 px-3 py-2.5 text-sm text-destructive"
          >
            <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" aria-hidden="true" />
            <span>{validationError}</span>
          </div>
        )}

        {/* Action buttons */}
        <div className="flex flex-col sm:flex-row gap-2">
          <Button
            type="button"
            variant="outline"
            onClick={() => inputRef.current?.click()}
            disabled={isBusy}
            className="flex-1"
          >
            <Upload className="w-4 h-4" aria-hidden="true" />
            Browse file
          </Button>
          <Button
            type="button"
            variant="outline"
            onClick={() => cameraInputRef.current?.click()}
            disabled={isBusy}
            className="flex-1"
          >
            <Camera className="w-4 h-4" aria-hidden="true" />
            Take photo
          </Button>
        </div>

        {/* Check quality button */}
        <Button
          type="button"
          disabled={!selectedFile || isBusy}
          onClick={() => void handleCheckQuality()}
          className="w-full"
          size="lg"
        >
          {isAnalyzePending ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
              Checking quality…
            </>
          ) : (
            <>
              <ImageIcon className="w-4 h-4" aria-hidden="true" />
              Check quality
            </>
          )}
        </Button>
      </div>
    );
  }

  // ── Step B: quality result ─────────────────────────────────────────────────
  return (
    <div className="space-y-5">
      {/* Preview strip */}
      {preview && selectedFile && (
        <div className="flex items-center gap-3 rounded-xl border border-border bg-muted/40 p-3">
          <img
            src={preview}
            alt="Selected meal thumbnail"
            className="w-16 h-16 rounded-lg object-cover shrink-0 border border-border"
          />
          <div className="min-w-0 flex-1">
            <p className="text-sm font-medium text-foreground truncate">{selectedFile.name}</p>
            <p className="text-xs text-muted-foreground">{formatBytes(selectedFile.size)}</p>
          </div>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={reset}
            disabled={isBusy}
            aria-label="Choose another image"
          >
            <RotateCcw className="w-4 h-4 mr-1.5" aria-hidden="true" />
            Retake
          </Button>
        </div>
      )}

      {/* Checklist */}
      {report && <QualityChecklist report={report} />}

      {/* Meal slot & date selection before saving */}
      {report && (
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-border bg-muted/30 px-3.5 py-2.5 text-xs">
          <span className="font-medium text-foreground">Log as:</span>
          <select
            value={mealType}
            onChange={(e) => setMealType(e.target.value as MealType)}
            aria-label="Select meal slot"
            className="h-8 px-2.5 rounded-md border border-input bg-card text-foreground font-medium"
          >
            <option value="breakfast">Breakfast</option>
            <option value="lunch">Lunch</option>
            <option value="snacks">Snacks</option>
            <option value="dinner">Dinner</option>
          </select>
          <input
            type="date"
            value={loggedDate}
            onChange={(e) => setLoggedDate(e.target.value)}
            aria-label="Select meal date"
            className="h-8 px-2.5 rounded-md border border-input bg-card text-foreground"
          />
        </div>
      )}

      {/* Save controls */}
      {report && report.overall === 'pass' && (
        <Button
          type="button"
          size="lg"
          className="w-full"
          disabled={isUploadPending}
          onClick={() => void handleSave(false)}
        >
          {isUploadPending ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
              Saving…
            </>
          ) : (
            <>
              <CheckCircle2 className="w-4 h-4" aria-hidden="true" />
              Save &amp; continue
            </>
          )}
        </Button>
      )}

      {report && report.overall !== 'pass' && (
        <div className="space-y-3 rounded-xl border border-amber-200 bg-amber-50/60 p-4">
          <div className="flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-600 mt-0.5 shrink-0" aria-hidden="true" />
            <p className="text-sm text-amber-800 font-medium">
              Some checks need attention. For best results, retake the photo using the tips above.
            </p>
          </div>

          {/* Acknowledge checkbox */}
          <label className="flex items-start gap-2.5 cursor-pointer group">
            <input
              type="checkbox"
              checked={acknowledged}
              onChange={(e) => setAcknowledged(e.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-amber-400 text-amber-600 focus:ring-amber-500 cursor-pointer"
              aria-label="I understand — use this photo anyway"
            />
            <span className="text-sm text-amber-800 leading-snug group-hover:text-amber-900 transition-colors">
              I understand — use this photo anyway
            </span>
          </label>

          {/* Save anyway + retake */}
          <div className="flex flex-col sm:flex-row gap-2 pt-1">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={reset}
              disabled={isUploadPending}
              className="flex-1 border-amber-300 text-amber-800 hover:bg-amber-100"
            >
              <RotateCcw className="w-3.5 h-3.5 mr-1.5" aria-hidden="true" />
              Retake / choose another
            </Button>
            <Button
              type="button"
              size="sm"
              disabled={!acknowledged || isUploadPending}
              onClick={() => void handleSave(true)}
              className="flex-1 bg-amber-600 hover:bg-amber-700 text-white disabled:opacity-50"
            >
              {isUploadPending ? (
                <>
                  <Loader2 className="w-3.5 h-3.5 animate-spin mr-1.5" aria-hidden="true" />
                  Saving…
                </>
              ) : (
                'Use anyway & save'
              )}
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

export default UploadDropzone;
