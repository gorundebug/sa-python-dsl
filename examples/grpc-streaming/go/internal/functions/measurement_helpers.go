package functions

import (
	"example.com/measurementstreams/measurementworker/internal/types"
	"fmt"
)

func measurementKey(value types.Measurement) string {
	return fmt.Sprintf("%s:%d", value.ID, value.Index)
}
func validateMeasurement(value types.Measurement) error {
	if value.ID == "" || value.Count < 1 || value.Count > 32 {
		return fmt.Errorf("invalid measurement batch")
	}
	return nil
}

type MeasurementState struct {
	received  int32
	aggregate types.Measurement
}
