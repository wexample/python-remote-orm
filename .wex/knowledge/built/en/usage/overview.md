## Keeping the calls

```python
from wexample_orm.session.abstract_session_factory import AbstractSessionFactory
from wexample_remote import RemoteReporter
from wexample_remote_orm import TrafficRecorder

recorder = TrafficRecorder(
    session_factory=AbstractSessionFactory(dsn="postgresql+psycopg://user:password@db/app"),
    excluded_hosts=["mercure:3000"],          # what the process asks at every turn
)
reporter = RemoteReporter()
reporter.add_listener(recorder)
```

Every call told to the reporter — by a gateway's `ReportingTransport`, by `observe()` — is now kept; its signals are not. The database is the Symfony application's, whose table `symfony-remote-traffic` creates by its migration: this package creates nothing.

The calls wait in memory and are written by fifty, by `recorder.flush()`, and when the process ends. A row that cannot be written — the table missing, the database gone — is logged to the recorder's `logger` and let go: keeping the traffic never fails the work that made it. `enabled=False` keeps nothing.

## Leaving the signals for the incidents

```python
from wexample_remote_orm import SignalRecorder

reporter.add_listener(SignalRecorder(session_factory=factory))
```

Every failure, anomaly and recovery told to the reporter — by a `RemoteGuard`, by the code of a remote — is left in `monitoring_pending_signal`, the table `symfony-monitoring` declares. The Symfony application reads it every minute and turns each signal into an incident, alerts included, as it does its own: Python opens no incident itself.

A failure or an anomaly is written at once. A recovery comes with every call that works: of those of one remote and one code, only the last waits, written with the next failure — before it — or when the buffer is written.

## What a row holds

What PHP writes for the same call: the remote's key, the method, the host and the address, the status (none for what is no request), whether it failed, its duration, the bytes each way, when it started — in UTC —, the error and the beginning of what an error answered. The id is a UUIDv7 made from the time of the call, so the rows of a same second read in the order the calls were made.

No credential is in it: `RemoteCall` redacts by the rules PHP's does. PHP also runs the app's own maskers (`symfony-security`) over the address and the texts; Python has none, so a secret neither declared by the remote nor given away by the name of its parameter stays as `RemoteCall` left it.
