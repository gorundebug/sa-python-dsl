package functions

import (
	"context"
	"github.com/aws/aws-sdk-go-v2/aws"
	runtimecfg "github.com/gorundebug/servicelib/runtime/config"

	"example.com/storage-query/storageworker/internal/types"
	"github.com/aws/aws-sdk-go-v2/service/s3"

	"github.com/gorundebug/servicelib/dataquery"
	"github.com/gorundebug/servicelib/dataquery/s3aws"
	"github.com/gorundebug/servicelib/runtime"
	"github.com/gorundebug/servicelib/runtime/environment"
)

type deleteObjectQueryHandler = s3aws.DeleteObjectHandler[DeleteObjectQueryHandlerState, *types.StorageRequest, *types.StorageResult, error]

var _ deleteObjectQueryHandler = (*DeleteObjectQuery)(nil)

type DeleteObjectQueryHandlerState = *requestState
type DeleteObjectQuery struct{}

type DeleteObjectQueryDependencies struct{}

func MakeEndpointConsumerDeleteObjectQuery(stream runtime.TypedQueryStream[*types.StorageRequest, *types.StorageResult, error], client s3aws.DeleteObjectClient, handler deleteObjectQueryHandler) (runtime.Consumer[*types.StorageRequest], error) {
	return s3aws.MakeDeleteObjectEndpointConsumer[DeleteObjectQueryHandlerState, *types.StorageRequest, *types.StorageResult, error](stream, client, handler)
}
func (ep *DeleteObjectQuery) BeginRequest(ctx context.Context, _ dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error]) (context.Context, DeleteObjectQueryHandlerState, error) {
	return ctx, &requestState{}, nil
}
func (ep *DeleteObjectQuery) BuildRequest(ctx context.Context, _ dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error], state DeleteObjectQueryHandlerState, value *types.StorageRequest) (*s3.DeleteObjectInput, error) {
	state.requestID = value.RequestID
	return &s3.DeleteObjectInput{
		Bucket: aws.String("query-example"),
		Key:    aws.String(value.Key),
	}, nil
}
func (ep *DeleteObjectQuery) HandleResult(ctx context.Context, sc dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error], state DeleteObjectQueryHandlerState, result *s3.DeleteObjectOutput) error {
	sc.Collect(ctx, &types.StorageResult{
		RequestID: state.requestID,
		Kind:      "command",
	})
	return nil
}

// Native resources close before EndRequest. StreamContext is supplied by the SDK.
func (ep *DeleteObjectQuery) EndRequest(ctx context.Context, sc dataquery.StreamContext[*types.StorageRequest, *types.StorageResult, error], err error, state DeleteObjectQueryHandlerState) {
	finishQuery(ctx, sc, state, err)
}
func MakeDeleteObjectQuery(_ context.Context, cfg *runtimecfg.QueryEndpointConfig, _ environment.ServiceEnvironment, _ *DeleteObjectQueryDependencies) (*DeleteObjectQuery, error) {
	return &DeleteObjectQuery{}, nil
}
