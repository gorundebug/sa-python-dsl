package types

// Kinds of a TransferResult.
const (
	TransferCompleted = "completed"
	TransferFailed    = "failed"
)

type TransferResult struct {
	RequestID string
	Kind      string
	Balance   int64
	Detail    string
}
