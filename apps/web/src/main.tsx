import "./index.css";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { lazy, StrictMode, Suspense, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, RouterProvider } from "react-router-dom";

import { Layout, Loading } from "@/components/layout/Layout";
import { bootTheme } from "@/lib/theme";
import { AuthGate } from "@/pages/Auth";
import { WelcomePage } from "@/pages/Welcome";
import { Dashboard } from "@/pages/Dashboard";
import { CoursesPage, PathPage, PathsPage, TrackPage } from "@/pages/Learn";
import { CalendarPage, PlanNewPage } from "@/pages/Calendar";
import { InterviewSessionPage, InterviewsPage } from "@/pages/Interviews";

// Pages that pull in Monaco load lazily so the dashboard stays light.
const LessonPage = lazy(() => import("@/pages/Lesson").then((m) => ({ default: m.LessonPage })));
const ProblemsPage = lazy(() => import("@/pages/Problems").then((m) => ({ default: m.ProblemsPage })));
const ProblemPage = lazy(() => import("@/pages/Problems").then((m) => ({ default: m.ProblemPage })));
const SubmissionsPage = lazy(() => import("@/pages/Problems").then((m) => ({ default: m.SubmissionsPage })));
const PlaygroundPage = lazy(() => import("@/pages/Workspace").then((m) => ({ default: m.PlaygroundPage })));
const SnippetsPage = lazy(() => import("@/pages/Workspace").then((m) => ({ default: m.SnippetsPage })));
const NotesPage = lazy(() => import("@/pages/Workspace").then((m) => ({ default: m.NotesPage })));
const BookmarksPage = lazy(() => import("@/pages/Workspace").then((m) => ({ default: m.BookmarksPage })));
const SettingsPage = lazy(() => import("@/pages/Workspace").then((m) => ({ default: m.SettingsPage })));

const LabsPage = lazy(() => import("@/pages/Labs").then((m) => ({ default: m.LabsPage })));
const LabPage = lazy(() => import("@/pages/Labs").then((m) => ({ default: m.LabPage })));

const queryClient = new QueryClient({
  defaultOptions: { queries: { staleTime: 5_000, retry: 1, refetchOnWindowFocus: true } },
});

const S = (n: ReactNode) => <Suspense fallback={<Loading />}>{n}</Suspense>;

const router = createBrowserRouter([
  {
    element: (
      <AuthGate>
        <Layout />
      </AuthGate>
    ),
    children: [
      { path: "/", element: <Dashboard /> },
      { path: "/welcome", element: <WelcomePage /> },
      { path: "/courses", element: <CoursesPage /> },
      { path: "/learn/:track", element: <TrackPage /> },
      { path: "/learn/:track/*", element: S(<LessonPage />) },
      { path: "/labs", element: S(<LabsPage />) },
      { path: "/labs/*", element: S(<LabPage />) },
      { path: "/paths", element: <PathsPage /> },
      { path: "/paths/:id", element: <PathPage /> },
      { path: "/calendar", element: <CalendarPage /> },
      { path: "/plan/new", element: <PlanNewPage /> },
      { path: "/problems", element: S(<ProblemsPage />) },
      { path: "/problems/:slug", element: S(<ProblemPage />) },
      { path: "/submissions", element: S(<SubmissionsPage />) },
      { path: "/interviews", element: <InterviewsPage /> },
      { path: "/interviews/:id", element: <InterviewSessionPage /> },
      { path: "/playground", element: S(<PlaygroundPage />) },
      { path: "/notes", element: S(<NotesPage />) },
      { path: "/snippets", element: S(<SnippetsPage />) },
      { path: "/bookmarks", element: S(<BookmarksPage />) },
      { path: "/settings", element: S(<SettingsPage />) },
    ],
  },
]);

bootTheme();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </StrictMode>,
);
