export interface TransferResult {
  readonly kind: "completed" | "failed";
  readonly requestId: string;
  /** Of the source account after the transfer. */
  readonly balance: number;
  /** The reason of a failure. */
  readonly detail: string;
}

export function failed(detail: string): TransferResult {
  return { kind: "failed", requestId: "", balance: 0, detail };
}
