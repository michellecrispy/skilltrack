import { Navigate, createBrowserRouter } from "react-router-dom";
import { LoginPage } from "../features/auth/LoginPage";
import { RegisterPage } from "../features/auth/RegisterPage";
import { GuestOnly, RequireAuth } from "../features/auth/routeGuards";
import { DashboardPage } from "../features/dashboard/DashboardPage";
import { SkillDetailPage } from "../features/skills/SkillDetailPage";
import { SkillFormPage } from "../features/skills/SkillFormPage";
import { SkillsPage } from "../features/skills/SkillsPage";
import { AppShell } from "./AppShell";
import { Root } from "./Root";

// A data router is needed for `useBlocker` (unsaved-changes warning on the skill form).
export const router = createBrowserRouter([
  {
    element: <Root />,
    children: [
      {
        element: <GuestOnly />,
        children: [
          { path: "/login", element: <LoginPage /> },
          { path: "/register", element: <RegisterPage /> },
        ],
      },
      {
        element: <RequireAuth />,
        children: [
          {
            element: <AppShell />,
            children: [
              { path: "/dashboard", element: <DashboardPage /> },
              { path: "/skills", element: <SkillsPage /> },
              { path: "/skills/new", element: <SkillFormPage /> },
              { path: "/skills/:skillId", element: <SkillDetailPage /> },
              { path: "/skills/:skillId/edit", element: <SkillFormPage /> },
            ],
          },
        ],
      },
      { path: "*", element: <Navigate to="/dashboard" replace /> },
    ],
  },
]);
