"""
Example dashboard queries for monitoring data.
Use these as templates for building your dashboard.
"""

from monitoring.database import get_db
from datetime import datetime, timedelta


def get_daily_guardrail_stats(user_id: str = None, days: int = 7):
    """Get guardrail statistics for the last N days."""
    db = get_db()
    end_date = datetime.now().date().isoformat()
    start_date = (datetime.now() - timedelta(days=days)).date().isoformat()
    
    metrics = db.get_guardrail_metrics(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date
    )
    
    print(f"\n📊 Guardrail Statistics (Last {days} days)")
    print("=" * 60)
    for metric in metrics:
        print(f"Date: {metric['date']}")
        print(f"  User: {metric['user_id']}")
        print(f"  Total Evaluations: {metric['total_evaluations']}")
        print(f"  Blocked: {metric['blocked_count']} ({metric['block_rate']*100:.1f}%)")
        print(f"  High Risk: {metric['high_risk_count']}")
        print()


def get_daily_eval_stats(user_id: str = None, days: int = 7):
    """Get evaluation statistics for the last N days."""
    db = get_db()
    end_date = datetime.now().date().isoformat()
    start_date = (datetime.now() - timedelta(days=days)).date().isoformat()
    
    metrics = db.get_eval_metrics(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date
    )
    
    print(f"\n📊 Evaluation Statistics (Last {days} days)")
    print("=" * 60)
    for metric in metrics:
        print(f"Date: {metric['date']}")
        print(f"  User: {metric['user_id']}")
        print(f"  Total Evaluations: {metric['total_evaluations']}")
        print(f"  Avg Overall Score: {metric['avg_overall_score']:.2f}")
        print(f"  Avg Correctness: {metric['avg_correctness']:.2f}")
        print(f"  Avg Relevance: {metric['avg_relevance']:.2f}")
        print(f"  Avg Completeness: {metric['avg_completeness']:.2f}")
        print(f"  Score Range: {metric['min_score']:.2f} - {metric['max_score']:.2f}")
        print()


def get_high_risk_incidents(limit: int = 10, user_id: str = None):
    """Get recent high-risk guardrail incidents."""
    db = get_db()
    incidents = db.get_high_risk_evaluations(limit=limit, user_id=user_id)
    
    print(f"\n⚠️ High-Risk Guardrail Incidents (Last {limit})")
    print("=" * 60)
    for incident in incidents:
        print(f"Date: {incident['created_at']}")
        print(f"  User: {incident['user_id']}")
        print(f"  Session: {incident['session_id']}")
        print(f"  Type: {incident['evaluation_type']}")
        print(f"  Risk Level: {incident['risk_level']}")
        print(f"  Action: {incident['action']}")
        print(f"  Passed: {incident['passed']}")
        if incident.get('user_input'):
            print(f"  User Input: {incident['user_input'][:100]}...")
        print()


def get_session_evaluation_summary(user_id: str, session_id: str):
    """Get complete evaluation summary for a session."""
    db = get_db()
    evaluations = db.get_session_evaluations(user_id, session_id)
    
    if not evaluations:
        print(f"No evaluations found for session {session_id}")
        return
    
    print(f"\n📋 Session Evaluation Summary")
    print("=" * 60)
    print(f"User: {user_id}")
    print(f"Session: {session_id}")
    print(f"Total Turns: {len(evaluations)}")
    print()
    
    avg_score = sum(e['overall_score'] for e in evaluations) / len(evaluations)
    print(f"Average Overall Score: {avg_score:.2f}")
    print()
    
    print("Turn-by-Turn Scores:")
    for eval_data in evaluations:
        print(f"  Turn {eval_data['turn_number']}: {eval_data['overall_score']:.2f}")
        print(f"    Correctness: {eval_data['correctness']:.2f}")
        print(f"    Relevance: {eval_data['relevance']:.2f}")
        print(f"    Completeness: {eval_data['completeness']:.2f}")
        print()


if __name__ == "__main__":
    # Example usage
    print("Dashboard Query Examples")
    print("=" * 60)
    
    # Get daily stats
    get_daily_guardrail_stats(days=7)
    get_daily_eval_stats(days=7)
    
    # Get high-risk incidents
    get_high_risk_incidents(limit=5)
    
    # Example: Get session evaluation (replace with actual IDs)
    # get_session_evaluation_summary(
    #     user_id="e92ec210-3917-51ce-a8e5-72cb8a33fe76",
    #     session_id="c44f0c32-cfa0-4b1f-bcba-35c66a75ae4d"
    # )

