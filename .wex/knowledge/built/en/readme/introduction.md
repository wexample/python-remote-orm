`wexample-remote-orm` keeps the requests a Python process makes to the services of others, a row each, in the table a Symfony application keeps its own in (`remote_traffic_call`, from `symfony-remote-traffic`): one table, one traffic console, whichever language asked. It also leaves what the remotes signal — failures, anomalies, recoveries — in the table `symfony-monitoring` turns into incidents (`monitoring_pending_signal`).

Both tables are declared by the Symfony packages; this one writes them through the entities generated from their export.

It is what a process adds when it wants its calls kept. A package that makes API calls depends on `wexample-remote` alone, which tells the calls and keeps nothing.
