import { useEffect, useRef, useState } from 'react';
import { brushStrokeToPolygon, clampPoint, type Point } from '@/lib/geometry';
import type { Region } from '@/types';

export type DrawMode = 'select' | 'polygon' | 'brush' | 'reference';

interface MaskOverlayProps {
  regions: Region[];
  imageWidth: number;
  imageHeight: number;
  threshold: number;
  hoveredId: number | null;
  onHover: (id: number | null) => void;
  drawMode?: DrawMode;
  brushRadius?: number;
  referenceBbox?: [number, number, number, number] | null;
  onFinishDraw?: (polygon: Point[]) => void;
  onFinishReferenceBox?: (bbox: [number, number, number, number]) => void;
  onCancelDraw?: () => void;
}

function hexToRgba(hex: string, alpha: number): string {
  const cleanHex = hex.replace('#', '');
  let r = 0, g = 0, b = 0;
  if (cleanHex.length === 6) {
    r = parseInt(cleanHex.slice(0, 2), 16);
    g = parseInt(cleanHex.slice(2, 4), 16);
    b = parseInt(cleanHex.slice(4, 6), 16);
  } else if (cleanHex.length === 3) {
    r = parseInt(cleanHex[0] + cleanHex[0], 16);
    g = parseInt(cleanHex[1] + cleanHex[1], 16);
    b = parseInt(cleanHex[2] + cleanHex[2], 16);
  } else {
    return `rgba(99,102,241,${alpha})`;
  }
  return `rgba(${r},${g},${b},${alpha})`;
}

export function MaskOverlay({
  regions,
  imageWidth,
  imageHeight,
  hoveredId,
  onHover,
  drawMode = 'select',
  brushRadius = 24,
  referenceBbox = null,
  onFinishDraw,
  onFinishReferenceBox,
  onCancelDraw,
}: MaskOverlayProps) {
  const svgRef = useRef<SVGSVGElement>(null);

  // Polygon drawing state
  const [polyPoints, setPolyPoints] = useState<Point[]>([]);
  const [cursorPt, setCursorPt] = useState<Point | null>(null);

  // Brush drawing state
  const [brushStroke, setBrushStroke] = useState<Point[]>([]);
  const [isBrushing, setIsBrushing] = useState(false);

  // Reference box drag state
  const [refStart, setRefStart] = useState<Point | null>(null);
  const [refEnd, setRefEnd] = useState<Point | null>(null);

  // Reset in-progress drawing when drawMode changes
  useEffect(() => {
    setPolyPoints([]);
    setBrushStroke([]);
    setIsBrushing(false);
    setRefStart(null);
    setRefEnd(null);
    setCursorPt(null);
  }, [drawMode]);

  // Keyboard shortcuts while drawing
  useEffect(() => {
    if (drawMode === 'select') return;
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') {
        setPolyPoints([]);
        setBrushStroke([]);
        setIsBrushing(false);
        onCancelDraw?.();
      } else if (e.key === 'Enter' && drawMode === 'polygon' && polyPoints.length >= 3) {
        onFinishDraw?.(polyPoints);
        setPolyPoints([]);
      } else if (e.key === 'Backspace' && drawMode === 'polygon' && polyPoints.length > 0) {
        e.preventDefault();
        setPolyPoints((prev) => prev.slice(0, -1));
      }
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [drawMode, polyPoints, onFinishDraw, onCancelDraw]);

  function clientToImageCoords(clientX: number, clientY: number): Point {
    const svg = svgRef.current;
    if (!svg) return [0, 0];
    const ctm = svg.getScreenCTM();
    if (!ctm) return [0, 0];
    const pt = svg.createSVGPoint();
    pt.x = clientX;
    pt.y = clientY;
    const transformed = pt.matrixTransform(ctm.inverse());
    return clampPoint(transformed.x, transformed.y, imageWidth, imageHeight);
  }

  function handleSvgClick(e: React.MouseEvent<SVGSVGElement>) {
    if (drawMode !== 'polygon') return;
    const pt = clientToImageCoords(e.clientX, e.clientY);

    // Close polygon if clicking near the first vertex
    if (polyPoints.length >= 3) {
      const [fx, fy] = polyPoints[0];
      const closeThreshold = Math.max(10, Math.min(20, imageWidth / 40));
      if (Math.hypot(pt[0] - fx, pt[1] - fy) <= closeThreshold) {
        onFinishDraw?.(polyPoints);
        setPolyPoints([]);
        return;
      }
    }

    setPolyPoints((prev) => [...prev, pt]);
  }

  function handleSvgDoubleClick(e: React.MouseEvent<SVGSVGElement>) {
    if (drawMode !== 'polygon') return;
    e.preventDefault();
    if (polyPoints.length >= 3) {
      onFinishDraw?.(polyPoints);
      setPolyPoints([]);
    }
  }

  function handlePointerDown(e: React.PointerEvent<SVGSVGElement>) {
    if (drawMode === 'brush') {
      e.currentTarget.setPointerCapture(e.pointerId);
      const pt = clientToImageCoords(e.clientX, e.clientY);
      setIsBrushing(true);
      setBrushStroke([pt]);
    } else if (drawMode === 'reference') {
      e.currentTarget.setPointerCapture(e.pointerId);
      const pt = clientToImageCoords(e.clientX, e.clientY);
      setRefStart(pt);
      setRefEnd(pt);
    }
  }

  function handlePointerMove(e: React.PointerEvent<SVGSVGElement>) {
    if (drawMode === 'select') return;
    const pt = clientToImageCoords(e.clientX, e.clientY);
    setCursorPt(pt);

    if (drawMode === 'brush' && isBrushing) {
      setBrushStroke((prev) => {
        const last = prev[prev.length - 1];
        if (last && Math.hypot(pt[0] - last[0], pt[1] - last[1]) < 3) {
          return prev;
        }
        return [...prev, pt];
      });
    } else if (drawMode === 'reference' && refStart) {
      setRefEnd(pt);
    }
  }

  function handlePointerUp(e: React.PointerEvent<SVGSVGElement>) {
    if (drawMode === 'brush' && isBrushing) {
      e.currentTarget.releasePointerCapture(e.pointerId);
      setIsBrushing(false);
      if (brushStroke.length > 0) {
        const polygon = brushStrokeToPolygon(brushStroke, brushRadius, imageWidth, imageHeight);
        if (polygon.length >= 3) {
          onFinishDraw?.(polygon);
        }
      }
      setBrushStroke([]);
    } else if (drawMode === 'reference' && refStart && refEnd) {
      e.currentTarget.releasePointerCapture(e.pointerId);
      const x1 = Math.min(refStart[0], refEnd[0]);
      const y1 = Math.min(refStart[1], refEnd[1]);
      const x2 = Math.max(refStart[0], refEnd[0]);
      const y2 = Math.max(refStart[1], refEnd[1]);
      setRefStart(null);
      setRefEnd(null);
      if (x2 - x1 >= 8 && y2 - y1 >= 8) {
        onFinishReferenceBox?.([x1, y1, x2, y2]);
      }
    }
  }

  const isDrawing = drawMode !== 'select';

  return (
    <svg
      ref={svgRef}
      className={`absolute inset-0 w-full h-full ${
        isDrawing ? 'pointer-events-auto cursor-crosshair' : 'pointer-events-none'
      }`}
      viewBox={`0 0 ${imageWidth} ${imageHeight}`}
      preserveAspectRatio="xMidYMid meet"
      aria-hidden={!isDrawing}
      onClick={handleSvgClick}
      onDoubleClick={handleSvgDoubleClick}
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerUp}
      onPointerLeave={() => setCursorPt(null)}
    >
      {/* Existing regions */}
      {regions.map((region) => {
        const isHovered = hoveredId === region.id;
        const fillOpacity = isHovered ? 0.55 : 0.35;
        const strokeWidth = isHovered ? 3 : 1.5;
        const strokeDasharray = region.needs_review ? '8 6' : undefined;
        const fillColor = hexToRgba(region.color, fillOpacity);
        const strokeColor = region.color;

        const validPolygon = region.polygon.filter(
          (pt) => Array.isArray(pt) && pt.length >= 2
        );
        let pointsAttr: string;
        if (validPolygon.length >= 3) {
          pointsAttr = validPolygon.map(([x, y]) => `${x},${y}`).join(' ');
        } else {
          const [x1, y1, x2, y2] = region.bbox;
          pointsAttr = `${x1},${y1} ${x2},${y1} ${x2},${y2} ${x1},${y2}`;
        }

        const [bx, by] = region.bbox;
        const confPart =
          region.source === 'manually_added'
            ? 'manual'
            : `${Math.round(region.confidence * 100)}%`;
        const labelText = `${region.label} (${confPart})`;
        const fontSize = Math.max(10, Math.min(14, imageWidth / 60));
        const charWidth = fontSize * 0.62;
        const warningIconWidth = region.needs_review ? fontSize + 4 : 0;
        const textWidth = labelText.length * charWidth + warningIconWidth;
        const rectPad = 5;
        const rectH = fontSize + rectPad * 2;
        const rectW = textWidth + rectPad * 2;
        const chipX = Math.max(2, Math.min(bx, imageWidth - rectW - 2));
        const chipY = Math.max(2, by - rectH - 2);

        return (
          <g key={region.id}>
            <polygon
              points={pointsAttr}
              fill={fillColor}
              stroke={strokeColor}
              strokeWidth={strokeWidth}
              strokeDasharray={strokeDasharray}
              strokeLinejoin="round"
              style={{
                pointerEvents: isDrawing ? 'none' : 'auto',
                cursor: isDrawing ? 'crosshair' : 'pointer',
                outline: 'none',
              }}
              tabIndex={isDrawing ? -1 : 0}
              role="img"
              aria-label={`${region.label} region, ${confPart}${
                region.needs_review ? ', needs review' : ''
              }`}
              onMouseEnter={() => !isDrawing && onHover(region.id)}
              onMouseLeave={() => !isDrawing && onHover(null)}
              onFocus={() => !isDrawing && onHover(region.id)}
              onBlur={() => !isDrawing && onHover(null)}
            />

            <g style={{ pointerEvents: 'none' }}>
              <rect
                x={chipX + 1}
                y={chipY + 1}
                width={rectW}
                height={rectH}
                rx={3}
                ry={3}
                fill="rgba(0,0,0,0.35)"
              />
              <rect
                x={chipX}
                y={chipY}
                width={rectW}
                height={rectH}
                rx={3}
                ry={3}
                fill={region.color}
                fillOpacity={0.92}
              />
              <text
                x={chipX + rectPad}
                y={chipY + rectH / 2}
                dominantBaseline="middle"
                fontSize={fontSize}
                fontFamily="system-ui, sans-serif"
                fontWeight="600"
                fill="white"
                style={{ userSelect: 'none' }}
              >
                {labelText}
                {region.needs_review && (
                  <tspan dx={4} fontSize={fontSize} fill="#fde68a">
                    ⚠
                  </tspan>
                )}
              </text>
            </g>
          </g>
        );
      })}

      {/* Active polygon drawing preview */}
      {drawMode === 'polygon' && polyPoints.length > 0 && (
        <g style={{ pointerEvents: 'none' }}>
          <polyline
            points={[...polyPoints, ...(cursorPt ? [cursorPt] : [])]
              .map(([x, y]) => `${x},${y}`)
              .join(' ')}
            fill="rgba(99, 102, 241, 0.2)"
            stroke="#6366F1"
            strokeWidth={Math.max(2, imageWidth / 250)}
            strokeDasharray="6 4"
            strokeLinejoin="round"
          />
          {polyPoints.map(([x, y], idx) => (
            <circle
              key={idx}
              cx={x}
              cy={y}
              r={idx === 0 ? Math.max(5, imageWidth / 120) : Math.max(3.5, imageWidth / 160)}
              fill={idx === 0 ? '#22C55E' : '#6366F1'}
              stroke="white"
              strokeWidth={1.5}
            />
          ))}
        </g>
      )}

      {/* Active brush stroke preview */}
      {drawMode === 'brush' && (
        <g style={{ pointerEvents: 'none' }}>
          {brushStroke.length > 0 && (
            <polyline
              points={brushStroke.map(([x, y]) => `${x},${y}`).join(' ')}
              fill="none"
              stroke="rgba(99, 102, 241, 0.45)"
              strokeWidth={brushRadius * 2}
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          )}
          {cursorPt && (
            <circle
              cx={cursorPt[0]}
              cy={cursorPt[1]}
              r={brushRadius}
              fill="rgba(99, 102, 241, 0.15)"
              stroke="#6366F1"
              strokeWidth={Math.max(1.5, imageWidth / 350)}
            />
          )}
        </g>
      )}

      {/* Saved or in-progress reference object calibration box */}
      {(referenceBbox || (drawMode === 'reference' && refStart && refEnd)) && (
        <g style={{ pointerEvents: 'none' }}>
          {(() => {
            const box =
              drawMode === 'reference' && refStart && refEnd
                ? [
                    Math.min(refStart[0], refEnd[0]),
                    Math.min(refStart[1], refEnd[1]),
                    Math.max(refStart[0], refEnd[0]),
                    Math.max(refStart[1], refEnd[1]),
                  ]
                : referenceBbox!;
            const [rx1, ry1, rx2, ry2] = box;
            return (
              <>
                <rect
                  x={rx1}
                  y={ry1}
                  width={Math.max(1, rx2 - rx1)}
                  height={Math.max(1, ry2 - ry1)}
                  fill="rgba(6, 182, 212, 0.18)"
                  stroke="#06B6D4"
                  strokeWidth={Math.max(2, imageWidth / 250)}
                  strokeDasharray="6 4"
                />
                <text
                  x={rx1 + 4}
                  y={Math.max(14, ry1 - 4)}
                  fontSize={Math.max(11, Math.min(14, imageWidth / 55))}
                  fontWeight="600"
                  fill="#06B6D4"
                >
                  Reference
                </text>
              </>
            );
          })()}
        </g>
      )}
    </svg>
  );
}

export default MaskOverlay;
