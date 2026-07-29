from __future__ import annotations

from noc_assurance.adapters import SOURCE_DEFINITIONS, fetch_integration_snapshots
from noc_assurance.models import Scenario


def test_all_source_contracts_return_explicitly_synthetic_records(scenario3: Scenario) -> None:
    snapshots = fetch_integration_snapshots(scenario3)

    assert len(snapshots) == 8
    assert {snapshot.source_id for snapshot in snapshots} == set(SOURCE_DEFINITIONS)
    assert len({snapshot.source_name for snapshot in snapshots}) == len(snapshots)
    for snapshot in snapshots:
        assert snapshot.synthetic is True
        assert snapshot.connection_status == "Not connected"
        assert snapshot.contract_status == "Read contract defined"
        assert snapshot.reference == scenario3.scenario_id
        assert snapshot.records
        assert snapshot.simulated_record_count >= len(snapshot.records)
        assert all(record["source_mode"] == "Synthetic" for record in snapshot.records)
        assert snapshot.summary_row()["mode"] == "Synthetic"


def test_performance_adapter_represents_all_synthetic_kpi_points(scenario3: Scenario) -> None:
    snapshots = {item.source_id: item for item in fetch_integration_snapshots(scenario3)}
    performance = snapshots["performance_management"]

    assert performance.simulated_record_count == sum(len(points) for points in scenario3.kpis.values())
    assert len(performance.records) == len(scenario3.kpis)
    assert performance.data_state == "Guardrail breach simulated"
    assert {record["metric"] for record in performance.records} == set(scenario3.kpis)


def test_source_states_follow_the_selected_scenario(scenario1: Scenario, scenario3: Scenario) -> None:
    first = {item.source_id: item for item in fetch_integration_snapshots(scenario1)}
    third = {item.source_id: item for item in fetch_integration_snapshots(scenario3)}

    assert first["performance_management"].data_state == "Telemetry gap simulated"
    assert first["vendor_cases"].data_state == "Not engaged"
    assert third["network_management"].data_state == "Reachable with service impact"
    assert third["alarm_management"].data_state == "Critical evidence simulated"
    assert third["log_management"].data_state == "Errors simulated"
    assert third["ticketing"].data_state == "Active incident simulated"
    assert third["cmdb"].data_state == "Drift simulated"
    assert third["vendor_cases"].data_state == "Response pending simulated"


def test_integration_snapshots_are_deterministic(scenario3: Scenario) -> None:
    assert fetch_integration_snapshots(scenario3) == fetch_integration_snapshots(scenario3)
