import { ConfidenceLegend } from '@/components/ConfidenceLegend';
import { UploadDropzone } from '@/components/UploadDropzone';
import { RecentUploads } from '@/components/RecentUploads';
import { BackendStatusBanner } from '@/components/BackendStatusBanner';
import { CaptureTipsPanel } from '@/components/CaptureTipsPanel';

export default function DashboardPage() {
  return (
    <div className="mx-auto w-full max-w-6xl px-4 sm:px-6 py-8 space-y-8">
      {/* Backend offline warning */}
      <BackendStatusBanner />

      {/* Hero */}
      <section>
        <h1 className="text-2xl sm:text-3xl font-black text-foreground leading-tight">
          Analyze your meal image
        </h1>
        <p className="text-muted-foreground mt-2 text-sm sm:text-base max-w-2xl">
          Upload a photo and get an instant image-quality assessment. Phase&nbsp;2 will
          layer ingredient detection, portion estimation, and nutrition scoring — all with
          the same confidence framework below.
        </p>
      </section>

      {/* Confidence legend */}
      <ConfidenceLegend />

      {/* Capture tips */}
      <section aria-label="Capture guidance">
        <CaptureTipsPanel />
      </section>

      {/* Upload panel */}
      <section>
        <div className="rounded-2xl border border-border bg-card shadow-sm p-6">
          <h2 className="text-base font-bold text-foreground mb-4 flex items-center gap-2">
            <span className="w-6 h-6 rounded-full bg-primary/10 text-primary text-xs font-black flex items-center justify-center">
              1
            </span>
            Upload a meal photo
          </h2>
          <UploadDropzone />
        </div>
      </section>

      {/* Recent uploads */}
      <section>
        <div className="rounded-2xl border border-border bg-card shadow-sm p-6">
          <h2 className="text-base font-bold text-foreground mb-5 flex items-center gap-2">
            <span className="w-6 h-6 rounded-full bg-primary/10 text-primary text-xs font-black flex items-center justify-center">
              2
            </span>
            Recent uploads
          </h2>
          <RecentUploads />
        </div>
      </section>
    </div>
  );
}
