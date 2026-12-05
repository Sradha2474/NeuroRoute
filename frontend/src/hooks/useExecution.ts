import { useCallback, useState } from "react";
import { getExecution, submitQuery } from "../services/executionService";
import type { ExecutionResponse, QueryRequest } from "../types/execution";
import { errorMessage } from "../utils/formatters";

export function useExecution() {
  const [execution, setExecution] = useState<ExecutionResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = useCallback(async (request: QueryRequest) => {
    setLoading(true);
    setError(null);
    setExecution(null);
    try {
      const queued = await submitQuery(request, { live: true });
      setExecution(queued);
      if (queued.status !== "queued" && queued.status !== "running") {
        setLoading(false);
      }
      return true;
    } catch (cause) {
      setError(errorMessage(cause));
      setLoading(false);
      return false;
    }
  }, []);

  const refresh = useCallback(async (executionId: string) => {
    try {
      const latest = await getExecution(executionId);
      setExecution(latest);
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setLoading(false);
    }
  }, []);

  return { execution, loading, error, run, refresh };
}
