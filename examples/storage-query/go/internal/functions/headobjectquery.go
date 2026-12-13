package functions

import (
	"context"
	"encoding/json"
	"github.com/aws/aws-sdk-go-v2/aws"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"

	"example.com/storage-query/storageworker/internal/types"
	"github.com/aws/aws-sdk-go-v2/service/s3"

	"github.com/gorundebug/servicelib/dataquery"
	"github.com/gorundebug/servicelib/dataquery/s3aws"
	"github.com/gorundebug/servicelib/runtime"
	"github.com/gorundebug/servicelib/runtime/environment"
)

type headObjectQueryHandler = s3aws.HeadObjectHandler[HeadObjectQueryHandlerState, *types.StorageRequest, *types.StorageResult, error]

var _ headObjectQueryHandler = (*HeadObjectQuery)(nil)

type HeadObjectQueryHandlerState = *requestState
type HeadObjectQuery struct{}

type HeadObjectQueryDependencies struct{}

func MakeEndpointConsumerHeadObjectQuery(stream runtime.TypedQueryStream[*types.StorageRequest, *types.StorageResult, error], client s3aws.HeadObjectClient, handler headObjectQueryHandler) (runtime.Consumer[*types.StorageRequest], error) {
	return s3aws.MakeHeadObjectEndpointConsumer[HeadObjectQueryHandlerState, *types.StorageRequest, *types.StorageResult, error](stream, client, handler)
}
func (ep *HeadObjectQuery) BeginRequest(ctx context.Context, _ dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error]) (context.Context, HeadObjectQueryHandlerState, error) {
	return ctx, &requestState{}, nil
}
func (ep *HeadObjectQuery) BuildRequest(ctx context.Context, _ dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error], state HeadObjectQueryHandlerState, value *types.StorageRequest) (*s3.HeadObjectInput, error) {
	state.requestID = value.RequestID
	return &s3.HeadObjectInput{
		Bucket: aws.String("query-example"),
		Key:    aws.String(value.Key),
	}, nil
}
func (ep *HeadObjectQuery) HandleResult(ctx context.Context, sc dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error], state HeadObjectQueryHandlerState, result *s3.HeadObjectOutput) error {
	payload, err := json.Marshal(struct {
		Size int64  `json:"size"`
		ETag string `json:"etag"`
	}{
		Size: aws.ToInt64(result.ContentLength),
		ETag: aws.ToString(result.ETag),
	})
	if err != nil {
		return err
	}
	sc.Collect(ctx, &types.StorageResult{
		RequestID: state.requestID,
		Kind:      "object",
		Value:     payload,
	})
	return nil
}

// Native resources close before EndRequest. StreamContext is supplied by the SDK.
func (ep *HeadObjectQuery) EndRequest(ctx context.Context, sc dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error], err error, state HeadObjectQueryHandlerState) {
	finishQuery(ctx, sc, state, err)
}
func MakeHeadObjectQuery(_ context.Context, cfg *runtimecfg.QueryEndpointConfig, _ environment.ServiceEnvironment, _ *HeadObjectQueryDependencies) (*HeadObjectQuery, error) {
	return &HeadObjectQuery{}, nil
}
