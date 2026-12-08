import { Routes, Route, Navigate } from 'react-router-dom';
import { Navbar } from '@/components/layout/Navbar';
import { Footer } from '@/components/layout/Footer';
import DashboardPage from '@/pages/DashboardPage';
import ImageDetailPage from '@/pages/ImageDetailPage';
import DailyNutritionPage from '@/pages/DailyNutritionPage';
import EvaluationPage from '@/pages/EvaluationPage';
import HistoryPage from '@/pages/HistoryPage';
import ProfilePage from '@/pages/ProfilePage';

export default function App() {
  return (
    <div className="min-h-screen bg-background text-foreground flex flex-col">
      <Navbar />
      <main className="flex-1">
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/images/:id" element={<ImageDetailPage />} />
          <Route path="/daily" element={<DailyNutritionPage />} />
          <Route path="/weekly" element={<DailyNutritionPage />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/evaluation" element={<EvaluationPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      <Footer />
    </div>
  );
}
