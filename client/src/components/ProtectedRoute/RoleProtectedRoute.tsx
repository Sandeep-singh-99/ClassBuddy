import { useAppDispatch, useAppSelector } from "@/hooks/hooks";
import { fetchTeacherGroupStatus } from "@/redux/slice/tSlice";
import DashboardSkeleton from "@/components/skeletons/DashboardSkeleton";
import type { ReactNode } from "react";
import { useEffect, useRef } from "react";
import { Navigate } from "react-router-dom";
import { toast } from "sonner";

interface RoleProtectedRouteProps {
  allowedRoles: string[];
  requireGroup?: boolean;
  children: ReactNode;
}

export default function RoleProtectedRoute({
  allowedRoles,
  requireGroup = false,
  children,
}: RoleProtectedRouteProps) {
  const dispatch = useAppDispatch();
  const { user } = useAppSelector((state) => state.auth);
  const { hasGroup } = useAppSelector((state) => state.teachers);
  const toastedRef = useRef<string | null>(null);

  useEffect(() => {
    if (user && user.role === "teacher" && hasGroup === null) {
      dispatch(fetchTeacherGroupStatus());
    }
  }, [user, hasGroup, dispatch]);

  useEffect(() => {
    if (!user) {
      if (toastedRef.current !== "unauthenticated") {
        toastedRef.current = "unauthenticated";
        toast.info("You must be logged in to access this page");
      }
      return;
    }
    if (!allowedRoles.includes(user.role)) {
      if (toastedRef.current !== "forbidden") {
        toastedRef.current = "forbidden";
        toast.info("You do not have permission to access this page");
      }
      return;
    }
    if (requireGroup && user.role === "teacher" && hasGroup === false) {
      if (toastedRef.current !== "no-group") {
        toastedRef.current = "no-group";
        toast.error("Please create a group first to access this feature.");
      }
    }
  }, [user, allowedRoles, requireGroup, hasGroup]);

  if (!user) {
    return <Navigate to="/" replace />;
  }

  if (!allowedRoles.includes(user.role)) {
    return <Navigate to="/" replace />;
  }

  if (requireGroup && user.role === "teacher" && hasGroup === null) {
    return <DashboardSkeleton />;
  }

  if (requireGroup && user.role === "teacher" && hasGroup === false) {
    return <Navigate to="/t-dashboard/home" replace />;
  }

  return children;
}
