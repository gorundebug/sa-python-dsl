package types

type TransferRequest struct {
	RequestID   string
	Source      string
	Destination string
	Amount      int64
}
