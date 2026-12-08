import { AlertCircle } from 'lucide-react';
import { Alert, AlertTitle, AlertDescription } from '@/components/ui/alert';
import { useHealth } from '@/hooks/useHealth';

export function BackendStatusBanner() {
  const { isError } = useHealth();

  if (!isError) return null;

  return (
    <Alert variant="destructive" className="animate-fade-in">
      <AlertCircle className="h-4 w-4" aria-hidden="true" />
      <AlertTitle>Backend is offline</AlertTitle>
      <AlertDescription>
        Cannot reach the FoodPlate Vision API on{' '}
        <code className="font-mono text-xs">http://localhost:8000</code>.
        Start the backend server (and ensure MongoDB is running), then reload
        the page.
      </AlertDescription>
    </Alert>
  );
}
