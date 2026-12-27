/** RequestID is unique to a transfer. */
export interface TransferRequest {
  readonly requestId: string;
  readonly source: string;
  readonly destination: string;
  readonly amount: number;
}
