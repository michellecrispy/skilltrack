import { Outlet } from "react-router-dom";
import { AuthProvider } from "../features/auth/AuthProvider";

/** Every route shares one authentication state. */
export function Root() {
  return (
    <AuthProvider>
      <Outlet />
    </AuthProvider>
  );
}
