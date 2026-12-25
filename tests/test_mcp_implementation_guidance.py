"""New-project discovery reaches guidance over MCP without executing user code."""
import asyncio
import json
import re
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from sa_dsl.architecture_guidance import IMPLEMENTATION_GUIDE
from sa_dsl.architecture_patterns import REVIEW_CHECKLIST


def test_codex_and_claude_resolve_the_same_implementation_skill():
    plugin = Path(__file__).resolve().parents[1] / 'plugins/service-architect'
    directories = []
    for client in ('.codex-plugin', '.claude-plugin'):
        manifest = json.loads((plugin / client / 'plugin.json').read_text())
        directories.append((plugin / manifest['skills']).resolve(strict=True))
    assert directories[0] == directories[1]
    assert (directories[0] / 'service-architect-implementation/SKILL.md').is_file()


def test_guidance_is_discoverable_from_handshake_project_and_object(tmp_path):
    marker = tmp_path / 'executed'
    (tmp_path / 'architecture.py').write_text(
        f"from pathlib import Path\nPath({str(marker)!r}).touch()\nraise RuntimeError('must not execute')\n"
    )
    manifest = tmp_path / '.service-architect/project.yaml'
    manifest.parent.mkdir()
    manifest.write_text('''version: 1
project:
  name: New project
authoring:
  mode: python
  entrypoint: architecture:project
canonical:
  output: build/project.yaml
generation:
  targets: [go]
''')

    async def run():
        server = StdioServerParameters(command=sys.executable,
            args=['-m', 'sa_dsl.mcp_server', '--workspace', str(tmp_path)])
        async with asyncio.timeout(30):
            async with stdio_client(server) as (reader, writer):
                async with ClientSession(reader, writer) as session:
                    initialized = await session.initialize()
                    handshake = set(re.findall(r'servicegen://authoring/[a-z-]+', initialized.instructions or ''))
                    assert {'servicegen://authoring/change-gates', 'servicegen://authoring/review-queue'} <= handshake

                    def payload(result):
                        assert not result.is_error
                        return result.structured_content or json.loads(result.content[0].text)

                    project = payload(await session.call_tool('inspect_project', {'project_path': '.'}))
                    uris = set(project['guidance'].values())
                    assert 'servicegen://authoring/implementation-guidelines' in uris
                    documents = {}
                    for uri in handshake | uris:
                        result = await session.read_resource(uri)
                        assert len(result.contents) == 1
                        document = json.loads(result.contents[0].text)
                        assert document['resource'] == uri and document.get('status') != 'not_found'
                        documents[uri] = document
                    for kind in ['index', 'pipeline', 'input', 'sink', 'substream', 'type']:
                        guide = payload(await session.call_tool('describe_architecture_object', {'kind': kind}))
                        assert guide['guidance'] == project['guidance']

                    index = json.loads((await session.read_resource('servicegen://authoring/index')).contents[0].text)
                    assert uris <= set(index['resources'])
                    implementation = documents[project['guidance']['implementation']]
                    assert implementation['modelingResource'] in documents
                    assert implementation['reviewResource'] in documents
                    # Check actual MCP publication, not just local skill text.
                    assert implementation['functionImplementations'] == IMPLEMENTATION_GUIDE['functionImplementations']
                    assert implementation['makerDependencies'] == IMPLEMENTATION_GUIDE['makerDependencies']
                    assert implementation['configurationAudit'] == IMPLEMENTATION_GUIDE['configurationAudit']
                    configuration_audit = ' '.join(implementation['configurationAudit'])
                    for requirement in ('unsigned', 'named option/limit records',
                                        'aliases or embedded fields', 'Properties',
                                        'identity bindings', 'security-policy snapshots',
                                        'build-time selectors', 'Workflow',
                                        'zero/default/overflow', 'placeholder limits'):
                        assert requirement in configuration_audit
                    config_rule = implementation['makerDependencies']['configuration']
                    for requirement in ('Properties', 'stream properties', 'endpoint properties',
                                        'SDK contract gap'):
                        assert requirement in config_rule
                    assert implementation['makerLifecycle'] == IMPLEMENTATION_GUIDE['makerLifecycle']
                    assert implementation['runtimeEntrypoints'] == IMPLEMENTATION_GUIDE['runtimeEntrypoints']
                    assert implementation['configurationDrivenBehavior'] == IMPLEMENTATION_GUIDE['configurationDrivenBehavior']
                    assert implementation['contractConsistency'] == IMPLEMENTATION_GUIDE['contractConsistency']
                    assert implementation['generationAndVerification'] == IMPLEMENTATION_GUIDE['generationAndVerification']
                    assert implementation['buildAndDeployment'] == IMPLEMENTATION_GUIDE['buildAndDeployment']
                    ownership_rule = ' '.join(implementation['generationAndVerification'])
                    for requirement in ('concrete ownership markers',
                                        'handwritten code or tests',
                                        'reserved generated filename marker',
                                        'Review every proposed deletion',
                                        'active authored check'):
                        assert requirement in ownership_rule
                    assert implementation['completionAndStartup'] == IMPLEMENTATION_GUIDE['completionAndStartup']
                    assert implementation['businessNodeReview'] == IMPLEMENTATION_GUIDE['businessNodeReview']
                    assert implementation['sdkChanges'] == IMPLEMENTATION_GUIDE['sdkChanges']
                    native_runtime_rule = ' '.join(implementation['sdkChanges'])
                    for requirement in ('native deterministic clock and scheduler',
                                        'ambient deadline checks', 'history replay',
                                        'Do not disable sandbox restrictions'):
                        assert requirement in native_runtime_rule
                    node_review = ' '.join(implementation['businessNodeReview'])
                    for requirement in ('potentially asynchronous', 'files/readers',
                                        'mutable values', 'fan-out', 'after the producer returns',
                                        'StreamContext directly to every', 'not manually retained framework context',
                                        'borrowed StreamContext'):
                        assert requirement in node_review
                    lifetime = implementation['completionAndStartup'][0]
                    for requirement in ('not downstream completion', 'defer', 'queued work',
                                        'received operation context', 'SubStream'):
                        assert requirement in lifetime
                    review = documents[implementation['reviewResource']]
                    assert review['lifecycleAndModules'] == REVIEW_CHECKLIST['lifecycleAndModules']
                    assert review['contractConsistency'] == REVIEW_CHECKLIST['contractConsistency']
                    assert review['execution'] == REVIEW_CHECKLIST['execution']
                    assert review['framework'] == REVIEW_CHECKLIST['framework']
                    assert review['buildAndDeployment'] == REVIEW_CHECKLIST['buildAndDeployment']
                    assert not marker.exists()

    asyncio.run(run())
