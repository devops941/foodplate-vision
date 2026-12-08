import { useEffect, useRef, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Search, Plus } from 'lucide-react';
import { searchFoods } from '@/api/foods';
import { cn } from '@/lib/utils';
import type { FoodSearchItem } from '@/types';

interface FoodAutocompleteProps {
  value?: string;
  placeholder?: string;
  kind?: 'all' | 'plate' | 'hidden';
  autoFocus?: boolean;
  onSelect: (item: FoodSearchItem) => void;
  onCancel?: () => void;
  className?: string;
}

export function FoodAutocomplete({
  value = '',
  placeholder = 'Search food database…',
  kind = 'all',
  autoFocus = false,
  onSelect,
  onCancel,
  className,
}: FoodAutocompleteProps) {
  const [query, setQuery] = useState(value);
  const [open, setOpen] = useState(true);
  const [activeIndex, setActiveIndex] = useState(0);
  const containerRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (autoFocus) {
      inputRef.current?.focus();
      inputRef.current?.select();
    }
  }, [autoFocus]);

  useEffect(() => {
    function handleOutside(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, []);

  const { data } = useQuery({
    queryKey: ['foods', 'search', kind, query],
    queryFn: () => searchFoods(query, kind, 15),
    staleTime: 60_000,
  });

  const items = data?.items ?? [];
  const trimmed = query.trim();
  const exactMatch = items.some(
    (i) =>
      i.display.toLowerCase() === trimmed.toLowerCase() ||
      i.name.toLowerCase() === trimmed.toLowerCase().replace(/\s+/g, '_')
  );

  const showCustomOption = trimmed.length > 0 && !exactMatch;
  const totalOptions = items.length + (showCustomOption ? 1 : 0);

  function selectCustom() {
    if (!trimmed) return;
    const machineName = trimmed.toLowerCase().replace(/\s+/g, '_');
    onSelect({
      name: machineName,
      display: trimmed,
      color: '#6366F1',
      category: kind === 'hidden' ? 'hidden' : 'plate',
      default_unit: kind === 'hidden' ? 'tsp' : 'g',
    });
    setOpen(false);
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setOpen(true);
      setActiveIndex((prev) => (totalOptions > 0 ? (prev + 1) % totalOptions : 0));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setOpen(true);
      setActiveIndex((prev) =>
        totalOptions > 0 ? (prev - 1 + totalOptions) % totalOptions : 0
      );
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (activeIndex < items.length && items[activeIndex]) {
        onSelect(items[activeIndex]);
        setOpen(false);
      } else if (showCustomOption) {
        selectCustom();
      }
    } else if (e.key === 'Escape') {
      e.preventDefault();
      setOpen(false);
      onCancel?.();
    }
  }

  return (
    <div ref={containerRef} className={cn('relative w-full', className)}>
      <div className="relative flex items-center">
        <Search
          className="w-3.5 h-3.5 text-muted-foreground absolute left-2.5 pointer-events-none"
          aria-hidden="true"
        />
        <input
          ref={inputRef}
          type="text"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setActiveIndex(0);
            setOpen(true);
          }}
          onFocus={() => setOpen(true)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          aria-label={placeholder}
          aria-expanded={open}
          role="combobox"
          aria-autocomplete="list"
          className="w-full h-8 pl-8 pr-2.5 text-sm rounded-md border border-input bg-background text-foreground shadow-sm focus:outline-none focus:ring-2 focus:ring-ring"
        />
      </div>

      {open && totalOptions > 0 && (
        <ul
          role="listbox"
          className="absolute z-50 mt-1 w-full max-h-56 overflow-y-auto rounded-lg border border-border bg-popover text-popover-foreground shadow-lg py-1 text-sm"
        >
          {items.map((item, idx) => (
            <li
              key={`${item.category}-${item.name}`}
              role="option"
              aria-selected={idx === activeIndex}
              onMouseEnter={() => setActiveIndex(idx)}
              onMouseDown={(e) => {
                e.preventDefault();
                onSelect(item);
                setOpen(false);
              }}
              className={cn(
                'flex items-center gap-2 px-2.5 py-1.5 cursor-pointer',
                idx === activeIndex ? 'bg-accent text-accent-foreground' : 'hover:bg-accent/50'
              )}
            >
              <span
                className="w-3 h-3 rounded-sm shrink-0 border border-black/15"
                style={{ backgroundColor: item.color }}
                aria-hidden="true"
              />
              <span className="flex-1 truncate font-medium">{item.display}</span>
              <span className="text-[10px] uppercase tracking-wide text-muted-foreground">
                {item.category === 'hidden' ? 'Hidden' : 'Plate'}
              </span>
            </li>
          ))}

          {showCustomOption && (
            <li
              role="option"
              aria-selected={activeIndex === items.length}
              onMouseEnter={() => setActiveIndex(items.length)}
              onMouseDown={(e) => {
                e.preventDefault();
                selectCustom();
              }}
              className={cn(
                'flex items-center gap-2 px-2.5 py-1.5 cursor-pointer border-t border-border/60 mt-0.5 pt-1.5',
                activeIndex === items.length
                  ? 'bg-accent text-accent-foreground'
                  : 'hover:bg-accent/50'
              )}
            >
              <Plus className="w-3.5 h-3.5 text-primary shrink-0" aria-hidden="true" />
              <span className="truncate">
                Use &ldquo;<span className="font-semibold">{trimmed}</span>&rdquo;
              </span>
            </li>
          )}
        </ul>
      )}
    </div>
  );
}

export default FoodAutocomplete;
