package types

type BalanceSnapshot struct {
	AccountID string
	Found     bool
	Balance   int64
	Isolation string
	ReadOnly  bool
	Failure   string
}
