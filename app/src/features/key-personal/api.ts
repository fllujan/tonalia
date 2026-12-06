// Personal key: compare the analysed keys with the keys in the user's tags, calibrate the
// key decision to them and apply it (engine: key_personal.py). Same flow as personal energy.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { request } from "../../lib/rpc";
import { libraryKeys } from "../library/api";

export const keyPersonalKeys = {
  all: ["keyPersonal"] as const,
  compare: ["keyPersonal", "compare"] as const,
};

/** Agreement with the tags; read from the database only, so it is cheap to ask again. */
export function useKeyComparison() {
  return useQuery({
    queryKey: keyPersonalKeys.compare,
    queryFn: () => request("keyPersonal.compare"),
  });
}

/** Re-reads the key in every file's tags (no audio is decoded). */
export function useReadKeyTags() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => request("keyPersonal.readTags"),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: keyPersonalKeys.all });
      void client.invalidateQueries({ queryKey: libraryKeys.all });
    },
  });
}

/** Keys decided again change the library: its tables and the comparison refresh. */
function useAfterRecompute() {
  const client = useQueryClient();
  return () => {
    void client.invalidateQueries({ queryKey: keyPersonalKeys.all });
    void client.invalidateQueries({ queryKey: libraryKeys.all });
  };
}

export function useCalibrateKey() {
  const after = useAfterRecompute();
  return useMutation({
    mutationFn: (apply: boolean) => request("keyPersonal.calibrate", { apply }),
    onSuccess: (result) => (result.applied ? after() : undefined),
  });
}

export function useRevertKey() {
  const after = useAfterRecompute();
  return useMutation({
    mutationFn: () => request("keyPersonal.revert"),
    onSuccess: after,
  });
}
