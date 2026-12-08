import { useState } from 'react';
import { Droplets, Plus, Trash2 } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { FoodAutocomplete } from '@/components/FoodAutocomplete';
import { cn } from '@/lib/utils';
import type {
  FoodSearchItem,
  HiddenIngredient,
  IngredientUnit,
  ItemSource,
} from '@/types';

interface HiddenIngredientsSectionProps {
  items: HiddenIngredient[];
  onAdd: (item: HiddenIngredient) => void;
  onUpdate: (id: string, patch: Partial<HiddenIngredient>) => void;
  onRemove: (id: string) => void;
}

const UNITS: IngredientUnit[] = ['tsp', 'tbsp', 'g', 'ml'];

const QUICK_CHIPS: FoodSearchItem[] = [
  { name: 'cooking_oil', display: 'Cooking Oil', color: '#EAB308', category: 'hidden', default_unit: 'tsp' },
  { name: 'ghee', display: 'Ghee', color: '#F59E0B', category: 'hidden', default_unit: 'tsp' },
  { name: 'sugar', display: 'Sugar', color: '#F8FAFC', category: 'hidden', default_unit: 'tsp' },
  { name: 'butter', display: 'Butter', color: '#FDE047', category: 'hidden', default_unit: 'tsp' },
  { name: 'salt', display: 'Salt', color: '#E2E8F0', category: 'hidden', default_unit: 'tsp' },
  { name: 'soy_sauce', display: 'Soy Sauce', color: '#451A03', category: 'hidden', default_unit: 'tbsp' },
  { name: 'gravy', display: 'Gravy', color: '#9A3412', category: 'hidden', default_unit: 'tbsp' },
  { name: 'cream', display: 'Cream', color: '#FFFBEB', category: 'hidden', default_unit: 'tbsp' },
];

const SOURCE_META: Record<ItemSource, { label: string; className: string }> = {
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

function makeId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  return `hid-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
}

export function HiddenIngredientsSection({
  items,
  onAdd,
  onUpdate,
  onRemove,
}: HiddenIngredientsSectionProps) {
  const [selectedFood, setSelectedFood] = useState<FoodSearchItem | null>(null);
  const [quantity, setQuantity] = useState<string>('1');
  const [unit, setUnit] = useState<IngredientUnit>('tsp');
  const [autocompleteKey, setAutocompleteKey] = useState(0);

  function handleSelectFood(food: FoodSearchItem) {
    setSelectedFood(food);
    setUnit(food.default_unit || 'tsp');
  }

  function handleAddSelected(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedFood) return;
    const qty = parseFloat(quantity);
    if (Number.isNaN(qty) || qty <= 0) return;

    onAdd({
      id: makeId(),
      name: selectedFood.name,
      display: selectedFood.display,
      quantity: qty,
      unit,
      source: 'manually_added',
    });

    setSelectedFood(null);
    setQuantity('1');
    setAutocompleteKey((k) => k + 1);
  }

  function handleQuickChip(chip: FoodSearchItem) {
    onAdd({
      id: makeId(),
      name: chip.name,
      display: chip.display,
      quantity: 1,
      unit: chip.default_unit,
      source: 'manually_added',
    });
  }

  return (
    <div className="rounded-xl border border-border bg-muted/20 p-4 space-y-3.5">
      {/* Header */}
      <div className="flex flex-wrap items-center gap-2">
        <Droplets className="w-4 h-4 text-amber-600" aria-hidden="true" />
        <h3 className="text-sm font-semibold text-foreground">
          Hidden ingredients
        </h3>
        <span className="text-xs text-muted-foreground">
          Oil, ghee, sugar, butter, salt, sauces &amp; recipe ingredients the photo can&apos;t show
        </span>
      </div>

      {/* Quick-add chips */}
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="text-xs text-muted-foreground mr-1">Quick add:</span>
        {QUICK_CHIPS.map((chip) => (
          <button
            key={chip.name}
            type="button"
            onClick={() => handleQuickChip(chip)}
            className="inline-flex items-center gap-1 rounded-full border border-border bg-card px-2.5 py-0.5 text-xs font-medium text-foreground hover:bg-accent transition-colors"
          >
            <Plus className="w-3 h-3 text-muted-foreground" aria-hidden="true" />
            {chip.display}
          </button>
        ))}
      </div>

      {/* Search + quantity + unit form */}
      <form onSubmit={handleAddSelected} className="flex flex-wrap items-center gap-2">
        <div className="flex-1 min-w-[200px]">
          <FoodAutocomplete
            key={autocompleteKey}
            value={selectedFood?.display ?? ''}
            kind="all"
            placeholder="Search oil, ghee, sugar, sauce, spice…"
            onSelect={handleSelectFood}
          />
        </div>

        <input
          type="number"
          min="0.1"
          step="0.25"
          value={quantity}
          onChange={(e) => setQuantity(e.target.value)}
          aria-label="Ingredient quantity"
          className="w-20 h-8 px-2 text-sm rounded-md border border-input bg-background text-foreground tabular-nums focus:outline-none focus:ring-2 focus:ring-ring"
        />

        <select
          value={unit}
          onChange={(e) => setUnit(e.target.value as IngredientUnit)}
          aria-label="Ingredient unit"
          className="h-8 px-2 text-sm rounded-md border border-input bg-background text-foreground focus:outline-none focus:ring-2 focus:ring-ring"
        >
          {UNITS.map((u) => (
            <option key={u} value={u}>
              {u}
            </option>
          ))}
        </select>

        <Button
          type="submit"
          size="sm"
          disabled={!selectedFood || !(parseFloat(quantity) > 0)}
          className="h-8 gap-1"
        >
          <Plus className="w-3.5 h-3.5" aria-hidden="true" />
          Add
        </Button>
      </form>

      {/* Added hidden ingredients list */}
      {items.length > 0 && (
        <ul className="space-y-1.5" role="list">
          {items.map((item) => {
            const sourceMeta = SOURCE_META[item.source ?? 'manually_added'];
            return (
              <li
                key={item.id}
                className="flex flex-wrap items-center gap-2 rounded-lg border border-border bg-card px-3 py-2 text-sm"
              >
                <span className="font-medium text-foreground">{item.display}</span>
                <Badge
                  variant="outline"
                  className={cn('text-[10px] border', sourceMeta.className)}
                >
                  {sourceMeta.label}
                </Badge>

                <div className="ml-auto flex items-center gap-1.5">
                  <input
                    type="number"
                    min="0.1"
                    step="0.25"
                    value={item.quantity}
                    onChange={(e) => {
                      const val = parseFloat(e.target.value);
                      if (val > 0) {
                        onUpdate(item.id, { quantity: val, source: 'corrected' });
                      }
                    }}
                    aria-label={`${item.display} quantity`}
                    className="w-16 h-7 px-1.5 text-xs rounded border border-input bg-background text-foreground tabular-nums"
                  />
                  <select
                    value={item.unit}
                    onChange={(e) =>
                      onUpdate(item.id, {
                        unit: e.target.value as IngredientUnit,
                        source: 'corrected',
                      })
                    }
                    aria-label={`${item.display} unit`}
                    className="h-7 px-1.5 text-xs rounded border border-input bg-background text-foreground"
                  >
                    {UNITS.map((u) => (
                      <option key={u} value={u}>
                        {u}
                      </option>
                    ))}
                  </select>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => onRemove(item.id)}
                    aria-label={`Remove ${item.display}`}
                    className="h-7 w-7 p-0 text-muted-foreground hover:text-destructive"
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

export default HiddenIngredientsSection;
