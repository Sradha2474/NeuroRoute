import { Suspense, lazy } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import LoadingState from "./components/common/LoadingState";
import AppLayout from "./components/layout/AppLayout";

const Playground = lazy(() => import("./pages/Playground"));
const Benchmarks = lazy(() => import("./pages/Benchmarks"));
const ExecutionHistory = lazy(() => import("./pages/ExecutionHistory"));

export default function App() {
  return (
    <Routes>
      <Route
        index
        element={
          <Suspense fallback={<LoadingState />}>
            <Playground />
          </Suspense>
        }
      />
      <Route element={<AppLayout />}>
        <Route path="benchmarks" element={<Benchmarks />} />
        <Route path="history" element={<ExecutionHistory />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
