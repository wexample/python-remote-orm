## Architecture

### The entity is PHP's

src/wexample_remote_orm/entity/traffic_call.py is generated, not written: `wexample-orm`'s `EntityGenerator` reads src/wexample_remote_orm/data/entity/traffic_call.json — what `symfony-remote-traffic` ships of its `TrafficCall`, exported with its table and columns (`api:export:entities --with-orm`) — and writes src/wexample_remote_orm/entity/generated/traffic_call_generated.py, rewritten at each run, and the wrapper beside it, written once. The table is the one the PHP mapping names, `remote_traffic_call`, not the entity's name. Its attributes keep the PHP property names (`statusCode`), as every generated entity does.

When `TrafficCall` changes, `symfony-remote-traffic` exports it again (its `EntityExportTest` fails until it does); the json is copied here and the generator run again:

```bash
cp ../../../PHP/packages/wexample/symfony-remote-traffic/assets/data/entity/traffic_call.json src/wexample_remote_orm/data/entity/
python -c "from pathlib import Path; from wexample_orm.generator.entity_generator import EntityGenerator; EntityGenerator(package_dir=Path('src/wexample_remote_orm'), package_name='wexample_remote_orm').generate()"
```

The same goes for `PendingSignal` and `symfony-monitoring`'s `assets/data/entity/pending_signal.json`. Each test file checks that its generated entity has every column of its export.

### The recorders

src/wexample_remote_orm/common/abstract_recorder.py is what both share: a listener of `RemoteReporter`, a buffer of `BUFFER_SIZE`, a session of its own, a database error logged and let go, the id a UUIDv7 made from when it happened, a date written as its wall time in UTC — as PHP writes them.

src/wexample_remote_orm/common/traffic_recorder.py is the Python `TrafficRecorder` of `symfony-remote-traffic`, under the same name and by the same rules, hosts left out matched as the `host` column reads them.

src/wexample_remote_orm/common/signal_recorder.py leaves the signals in `monitoring_pending_signal` (src/wexample_remote_orm/data/entity/pending_signal.json, from `symfony-monitoring`), whose consumer turns them into incidents there: Python keeps no incident logic. A failure or an anomaly is written at once, with what waits before it; the recoveries of one remote, code and fingerprint wait as the last of them, since one comes with every call that works. Where PHP writes at the end of what made the calls — a response sent, a message handled —, a Python process has no such end but its own: the buffer is written at exit (`atexit`), and by whoever calls `flush()` sooner.

It writes through the generated entity rather than raw SQL: the columns are the export's, never typed twice.

### Tests

tests/test_traffic_recorder.py and tests/test_signal_recorder.py write in a SQLite file whose table is built from the generated entity: what a call or a signal becomes, the buffer, the hosts left out, the recoveries waiting as one, a database without the table.
