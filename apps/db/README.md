# Database initialization

The local Compose project initializes MySQL from 01-schema.sql, 02-demo.sql and 03-imax.sql
on its first start. The demo seed includes shared test credentials.

For EKS, verify the target database and existing tables first, then apply the
schema once from an authorized client with access to RDS. Use separate test
data and account credentials for a shared environment. Supply a stable,
random SECRET_KEY to all WAS replicas through the deployment's Secret setup.
The WAS accepts DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, and DB_NAME.

Run locally from the repository root:

    docker compose -p yimax-eun-demo up --build -d --wait
    python3 tests/demo_flow.py

Open http://127.0.0.1:18088/. The test books one available seat per run.

For an existing 100-seat demo, apply 03-imax.sql once before starting the updated WAS. Existing reservations keep their seat IDs.
