# FoodPlate Vision — Frontend

Meal Image Ingredient, Portion & Nutrition Intelligence — Phase 1 frontend.

## Requirements

- Node.js 18+ 
- Backend API running on `http://localhost:8000`

## Setup & Run

```powershell
cd frontend
npm install
npm run dev
```

The dev server starts at **http://localhost:5173**.

The Vite proxy forwards all `/api/*` requests to `http://localhost:8000`.

## Other Commands

```powershell
# Production build
npm run build

# Preview production build locally
npm run preview
```

## Notes

- Make sure the backend is running on port 8000 before using the app.
- If the backend is offline, the app will show a banner prompting you to start it.
- Supported upload formats: JPEG, PNG, WebP (max 15 MB).
