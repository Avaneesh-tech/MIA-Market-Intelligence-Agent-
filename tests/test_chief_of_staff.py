from agents.chief_of_staff import ChiefOfStaffAgent


def test_chief_of_staff_coordinates_specialists():
    result = ChiefOfStaffAgent().coordinate(
        {
            "event_id": "evt-1",
            "title": "RBI policy rate announcement",
            "description": "Government policy and rate signals affect banking sector flows.",
        }
    )

    assert result["event_id"] == "evt-1"
    assert len(result["analyst_findings"]) == 5
    assert result["confidence"] > 0
    assert result["executive_conclusion"]
