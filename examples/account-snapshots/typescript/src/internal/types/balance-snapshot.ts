export interface BalanceSnapshot {
  readonly accountId: string;
  readonly found: boolean;
  readonly balance: bigint;
  readonly isolation: string;
  readonly readOnly: boolean;
  readonly failure: string;
}
