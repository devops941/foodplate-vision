import { useState } from 'react';
import { Pencil, Trash2, Merge, Plus, Check, X } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { FoodAutocomplete } from '@/components/FoodAutocomplete';
import type { FoodSearchItem, ItemSource, Region } from '@/types';

interface RegionListProps {
  regions: Region[];
  hoveredId: number | null;
  onHover: (id: number | null) => void;
  onRename: (id: number, item: FoodSearchItem) => void;
  onRemove: (id: number) => void;
  onMerge: (ids: number[]) => void;
  onAddItem?: (item: FoodSearchItem) => void;
}

const SOURCE_META: Record<
  ItemSource,
  { label: string; className: string }
> = {
  detected: {
    label: 'Detected',
    className: 'bg-sky-100 text-sky-800 border-sky-200',
  },
  corrected: {
    label: 'Corrected',
    className: 'bg-amber-100 text-amber-800 border-amber-200',
  },
  manually_added: {
    label: 'Manually added',
    className: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  },
};

export function RegionList({
  regions,
  hoveredId,
  onHover,
  onRename,
  onRemove,
  onMerge,
  onAddItem,
}: RegionListProps) {
  const [editingId, setEditingId] = useState<number | null>(null);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [addingItem, setAddingItem] = useState(false);

  // Keep selectedIds valid if regions were removed/merged
  const validSelectedIds = selectedIds.filter((id) =>
    regions.some((r) => r.id === id)
  );

  function toggleSelect(id: number) {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  }

  function handleMergeClick() {
    if (validSelectedIds.length < 2) return;
    onMerge(validSelectedIds);
    setSelectedIds([]);
  }

  return (
    <div className="space-y-2.5">
      {/* Heading row */}
      <div className="flex flex-wrap items-center gap-2 px-1">
        <span className="text-sm font-semibold text-foreground">
          Plate regions &amp; items
        </span>
        <span className="text-xs text-muted-foreground tabular-nums">
          ({regions.length})
        </span>

        <div className="ml-auto flex items-center gap-2">
          {validSelectedIds.length >= 2 && (
            <Button
              type="button"
              size="sm"
              variant="secondary"
              onClick={handleMergeClick}
              className="h-7 gap-1.5 text-xs"
            >
              <Merge className="w-3.5 h-3.5" aria-hidden="true" />
              Merge selected ({validSelectedIds.length})
            </Button>
          )}
          {onAddItem && (
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => setAddingItem((v) => !v)}
              className="h-7 gap-1 text-xs"
            >
              <Plus className="w-3.5 h-3.5" aria-hidden="true" />
              Add item
            </Button>
          )}
        </div>
      </div>

      {/* Inline add-item autocomplete */}
      {addingItem && onAddItem && (
        <div className="flex items-center gap-2 rounded-lg border border-dashed border-primary/50 bg-primary/5 p-2.5">
          <div className="flex-1">
            <FoodAutocomplete
              kind="all"
              placeholder="Search food to add to plate…"
              autoFocus
              onSelect={(item) => {
                onAddItem(item);
                setAddingItem(false);
              }}
              onCancel={() => setAddingItem(false)}
            />
          </div>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => setAddingItem(false)}
            aria-label="Cancel add item"
            className="h-8 px-2"
          >
            <X className="w-4 h-4" />
          </Button>
        </div>
      )}

      {regions.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border bg-muted/40 px-4 py-7 text-center">
          <p className="text-sm text-muted-foreground">
            No plate items yet — run detection, draw a polygon/brush region above, or click{' '}
            <span className="font-medium text-foreground">Add item</span>.
          </p>
        </div>
      ) : (
        <ul className="space-y-1.5" role="list">
          {regions.map((region) => {
            const isHovered = hoveredId === region.id;
            const isEditing = editingId === region.id;
            const isSelected = validSelectedIds.includes(region.id);
            const source: ItemSource = region.source ?? 'detected';
            const sourceMeta = SOURCE_META[source];

            return (
              <li
                key={region.id}
                role="option"
                aria-selected={isHovered}
                onMouseEnter={() => onHover(region.id)}
                onMouseLeave={() => onHover(null)}
                className={cn(
                  'flex items-start gap-2.5 rounded-lg border px-3 py-2.5 transition-all duration-100',
                  isHovered
                    ? 'ring-2 ring-offset-1 bg-muted/60 border-transparent'
                    : 'border-border bg-card hover:bg-muted/30'
                )}
                style={
                  isHovered
                    ? ({
                        ['--tw-ring-color']: region.color,
                        borderColor: region.color,
                      } as React.CSSProperties)
                    : undefined
                }
              >
                {/* Selection checkbox for merging */}
                <input
                  type="checkbox"
                  checked={isSelected}
                  onChange={() => toggleSelect(region.id)}
                  aria-label={`Select ${region.label} for merging`}
                  className="mt-1 h-3.5 w-3.5 rounded border-input accent-primary cursor-pointer shrink-0"
                />

                {/* Color swatch */}
                <span
                  className="mt-1 w-3.5 h-3.5 shrink-0 rounded-sm border border-black/10"
                  style={{ backgroundColor: region.color }}
                  aria-hidden="true"
                />

                {/* Label + metadata / inline edit */}
                <div className="flex-1 min-w-0">
                  {isEditing ? (
                    <div className="flex items-center gap-1.5">
                      <div className="flex-1 max-w-xs">
                        <FoodAutocomplete
                          value={region.label}
                          kind="all"
                          placeholder="Search food name…"
                          autoFocus
                          onSelect={(item) => {
                            onRename(region.id, item);
                            setEditingId(null);
                          }}
                          onCancel={() => setEditingId(null)}
                        />
                      </div>
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={() => setEditingId(null)}
                        aria-label="Cancel rename"
                        className="h-8 px-2"
                      >
                        <X className="w-3.5 h-3.5" />
                      </Button>
                    </div>
                  ) : (
                    <>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="font-semibold text-sm text-foreground leading-tight">
                          {region.label}
                        </span>
                        {source !== 'manually_added' && (
                          <span className="text-xs text-muted-foreground tabular-nums font-medium">
                            {Math.round(region.confidence * 100)}%
                          </span>
                        )}
                        <Badge
                          variant="outline"
                          className={cn('text-[10px] border', sourceMeta.className)}
                        >
                          {sourceMeta.label}
                        </Badge>
                        {region.needs_review && (
                          <Badge
                            variant="secondary"
                            className="text-[10px] bg-amber-100 text-amber-800 border-amber-200 border"
                          >
                            Needs review
                          </Badge>
                        )}
                      </div>

                      {/* Quick-pick alternatives */}
                      {region.alternatives && region.alternatives.length > 1 && (
                        <p className="mt-1 text-xs text-muted-foreground flex flex-wrap items-center gap-1">
                          <span className="font-medium">or:</span>
                          {region.alternatives
                            .filter((alt) => alt.label !== region.label)
                            .slice(0, 3)
                            .map((alt) => (
                              <button
                                key={alt.label}
                                type="button"
                                onClick={() =>
                                  onRename(region.id, {
                                    name: alt.label,
                                    display: alt.label,
                                    color: region.color,
                                    category: 'plate',
                                    default_unit: 'g',
                                  })
                                }
                                className="inline-flex items-center gap-0.5 rounded px-1.5 py-0.5 bg-muted hover:bg-accent text-foreground transition-colors"
                                title={`Switch to ${alt.label}`}
                              >
                                <Check className="w-2.5 h-2.5 opacity-60" />
                                <span>{alt.label}</span>
                                <span className="tabular-nums opacity-70">
                                  ({Math.round(alt.confidence * 100)}%)
                                </span>
                              </button>
                            ))}
                        </p>
                      )}
                    </>
                  )}
                </div>

                {/* Action buttons */}
                <div className="flex items-center gap-1 shrink-0">
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => setEditingId(isEditing ? null : region.id)}
                    aria-label={`Rename ${region.label}`}
                    className="h-7 w-7 p-0 text-muted-foreground hover:text-foreground"
                    title="Rename region"
                  >
                    <Pencil className="w-3.5 h-3.5" />
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => onRemove(region.id)}
                    aria-label={`Remove ${region.label}`}
                    className="h-7 w-7 p-0 text-muted-foreground hover:text-destructive"
                    title="Remove region"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </Button>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

export default RegionList;
