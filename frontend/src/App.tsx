import { Suspense, lazy } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { AppShell } from '@/components/AppShell';
import { TooltipProvider } from '@/components/ui/tooltip';
import { ReplayProvider } from '@/replay/ReplayContext';
import { ThemeProvider } from '@/theme/ThemeContext';
import { IntroSplash } from '@/components/IntroSplash';

const HomePage = lazy(() => import('@/pages/HomePage').then((m) => ({ default: m.HomePage })));
const ReposPage = lazy(() => import('@/pages/ReposPage').then((m) => ({ default: m.ReposPage })));
const RepoDetailPage = lazy(() =>
  import('@/pages/RepoDetailPage').then((m) => ({ default: m.RepoDetailPage }))
);
const RunsPage = lazy(() => import('@/pages/RunsPage').then((m) => ({ default: m.RunsPage })));
const RunDetailPage = lazy(() =>
  import('@/pages/RunDetailPage').then((m) => ({ default: m.RunDetailPage }))
);
const TaskDetailPage = lazy(() =>
  import('@/pages/TaskDetailPage').then((m) => ({ default: m.TaskDetailPage }))
);
const ReplayPage = lazy(() => import('@/pages/ReplayPage').then((m) => ({ default: m.ReplayPage })));
const ReplayTaskDetailPage = lazy(() =>
  import('@/pages/ReplayTaskDetailPage').then((m) => ({ default: m.ReplayTaskDetailPage }))
);
const MetricsPage = lazy(() =>
  import('@/pages/MetricsPage').then((m) => ({ default: m.MetricsPage }))
);
const PipelinePage = lazy(() =>
  import('@/pages/PipelinePage').then((m) => ({ default: m.PipelinePage }))
);

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

function RouteSkeleton() {
  return (
    <div className="space-y-4">
      <div className="h-16 animate-pulse rounded-forge-lg bg-graphite-800" />
      <div className="h-64 animate-pulse rounded-forge-lg bg-graphite-800" />
    </div>
  );
}

export function App() {
  return (
    <ThemeProvider>
    <QueryClientProvider client={queryClient}>
      <IntroSplash />
      <TooltipProvider delayDuration={150}>
        <ReplayProvider>
          <BrowserRouter>
            <Suspense fallback={<RouteSkeleton />}>
              <Routes>
                <Route element={<AppShell />}>
                  <Route path="/" element={<HomePage />} />
                  <Route path="/repos" element={<ReposPage />} />
                  <Route path="/repos/:id" element={<RepoDetailPage />} />
                  <Route path="/runs" element={<RunsPage />} />
                  <Route path="/runs/:id" element={<RunDetailPage />} />
                  <Route path="/tasks/:id" element={<TaskDetailPage />} />
                  <Route path="/replay" element={<ReplayPage />} />
                  <Route path="/replay/tasks/:id" element={<ReplayTaskDetailPage />} />
                  <Route path="/metrics" element={<MetricsPage />} />
                  <Route path="/pipeline" element={<PipelinePage />} />
                </Route>
              </Routes>
            </Suspense>
          </BrowserRouter>
        </ReplayProvider>
      </TooltipProvider>
    </QueryClientProvider>
    </ThemeProvider>
  );
}

export default App;
