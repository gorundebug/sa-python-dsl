from pyservicelib_gorundebug.runtime.config.stream_types import ProcessStreamConfig
from pyservicelib_gorundebug.runtime.context.context import Context
from pyservicelib_gorundebug.runtime.environment import ServiceEnvironment

from ..functions import Record, RecordDependencies, RunTransfer, RunTransferDependencies, make_record, make_run_transfer
from .service_generated import GeneratedService


def install_call_makers(service: GeneratedService) -> None:
    """Supply the entries that business functions call.

    Call it from custom_makers_init in service.py.
    """

    async def run_transfer(ctx: Context, config: ProcessStreamConfig, environment: ServiceEnvironment) -> RunTransfer:
        transfer = service.get_transfer_transaction()
        environment.register_substream_call(transfer)
        return await make_run_transfer(ctx, config, environment, RunTransferDependencies(transfer=transfer))

    async def record(ctx: Context, config: ProcessStreamConfig, environment: ServiceEnvironment) -> Record:
        journal = service.get_journal_substream()
        environment.register_substream_call(journal)
        return await make_record(ctx, config, environment, RecordDependencies(journal=journal))

    service.makers.run_transfer = run_transfer
    service.makers.record = record
