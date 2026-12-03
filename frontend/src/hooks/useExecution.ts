import { useCallback, useState } from "react";
import { submitQuery } from "../services/executionService";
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
      setExecution(await submitQuery(request));
      return true;
    } catch (cause) {
      setError(errorMessage(cause));
      return false;
    } finally {
      setLoading(false);
    }
  }, []);

  return { execution, loading, error, run };
}
