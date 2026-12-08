import { useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Trash2, Clock, ImageOff, Loader2, Flag } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { useImages } from '@/hooks/useImages';
import { useDeleteImage } from '@/hooks/useDeleteImage';
import { imageFileUrl } from '@/api/images';
import { formatBytes, relativeTime, statusToVariant, statusLabel } from '@/lib/format';
import { cn } from '@/lib/utils';
import type { ImageRecord } from '@/types';

export function RecentUploads() {
  const navigate = useNavigate();
  const { data: images, isLoading } = useImages();
  const { mutate: deleteImage, isPending: isDeleting, variables: deletingId } = useDeleteImage();

  const handleSelect = useCallback(
    (record: ImageRecord) => {
      navigate(`/images/${record.id}`);
    },
    [navigate]
  );

  const handleDelete = useCallback(
    (e: React.MouseEvent, id: string) => {
      e.stopPropagation();
      deleteImage(id);
    },
    [deleteImage]
  );

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent, record: ImageRecord) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        handleSelect(record);
      }
    },
    [handleSelect]
  );

  if (isLoading) {
    return (
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: 3 }).map((_, i) => (
          <div key={i} className="rounded-xl border border-border overflow-hidden bg-card">
            <Skeleton className="aspect-video w-full" />
            <div className="px-3 py-2.5 space-y-2">
              <Skeleton className="h-4 w-3/4" />
              <Skeleton className="h-3 w-1/2" />
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (!images || images.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center gap-3 py-16 text-muted-foreground">
        <div className="w-14 h-14 rounded-2xl bg-muted flex items-center justify-center">
          <ImageOff className="w-7 h-7" aria-hidden="true" />
        </div>
        <div className="text-center">
          <p className="font-medium">No uploads yet</p>
          <p className="text-sm mt-1">Upload a meal photo above to get started.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      {images.map((img) => (
        <div
          key={img.id}
          role="button"
          tabIndex={0}
          aria-label={`View quality report for ${img.filename}`}
          onClick={() => handleSelect(img)}
          onKeyDown={(e) => handleKeyDown(e, img)}
          className={cn(
            'group relative rounded-xl border overflow-hidden cursor-pointer',
            'transition-all duration-200 bg-card',
            'border-border hover:border-primary/50 hover:shadow-sm',
            'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2'
          )}
        >
          {/* Thumbnail */}
          <div className="relative bg-muted aspect-video overflow-hidden">
            <img
              src={imageFileUrl(img.id)}
              alt={img.filename}
              className="w-full h-full object-cover transition-transform duration-300 group-hover:scale-105"
              loading="lazy"
            />
            {/* Status badge overlay */}
            <div className="absolute top-2 left-2 flex flex-col gap-1">
              <Badge variant={statusToVariant(img.quality.overall)} className="text-[10px]">
                {statusLabel(img.quality.overall)}
              </Badge>
              {img.flagged && (
                <Badge
                  variant="secondary"
                  className="text-[10px] bg-amber-100 text-amber-800 border-amber-300 flex items-center gap-1"
                >
                  <Flag className="w-2.5 h-2.5" aria-hidden="true" />
                  flagged
                </Badge>
              )}
            </div>
            {/* Delete button */}
            <Button
              variant="ghost"
              size="icon"
              type="button"
              aria-label={`Delete ${img.filename}`}
              onClick={(e) => handleDelete(e, img.id)}
              disabled={isDeleting && deletingId === img.id}
              className={cn(
                'absolute top-2 right-2 h-7 w-7',
                'opacity-0 group-hover:opacity-100 transition-opacity',
                'bg-black/60 hover:bg-red-600 text-white',
                'disabled:opacity-50 disabled:cursor-wait'
              )}
            >
              {isDeleting && deletingId === img.id ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" aria-hidden="true" />
              ) : (
                <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
              )}
            </Button>
          </div>

          {/* Info */}
          <div className="px-3 py-2.5">
            <p
              className="text-sm font-medium text-foreground truncate"
              title={img.filename}
            >
              {img.filename}
            </p>
            <div className="flex items-center justify-between mt-1">
              <span className="text-xs text-muted-foreground">
                {img.width}&times;{img.height}&nbsp;px&nbsp;&middot;&nbsp;{formatBytes(img.size_bytes)}
              </span>
              <span className="flex items-center gap-1 text-xs text-muted-foreground">
                <Clock className="w-3 h-3" aria-hidden="true" />
                {relativeTime(img.created_at)}
              </span>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

export default RecentUploads;
