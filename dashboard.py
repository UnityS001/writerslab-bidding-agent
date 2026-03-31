"""
WritersLab Bidding Agent - Dashboard
A simple CLI dashboard to view agent status, orders, and statistics.
Run: python3 dashboard.py
"""

import os
import sys
from datetime import datetime
from tabulate import tabulate

from config import Config
import database as db


def clear():
    os.system('cls' if os.name == 'nt' else 'clear')


def print_header():
    print("=" * 70)
    print("   WritersLab Bidding Agent — Dashboard")
    print(f"   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)


def show_stats():
    """Display summary statistics."""
    conn = db.get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT status, COUNT(*) as count FROM orders GROUP BY status")
    status_counts = {row['status']: row['count'] for row in cursor.fetchall()}

    cursor.execute("SELECT COUNT(*) as total FROM orders")
    total = cursor.fetchone()['total']

    cursor.execute("SELECT SUM(price) as total_value FROM orders WHERE status IN ('confirmed','current','finished')")
    total_value = cursor.fetchone()['total_value'] or 0

    cursor.execute("SELECT COUNT(*) as total FROM bid_attempts WHERE success=1 AND action='bid'")
    successful_bids = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(*) as total FROM bid_attempts WHERE success=1 AND action='confirm'")
    successful_confirms = cursor.fetchone()['total']

    cursor.close()
    conn.close()

    print("\n📊 STATISTICS")
    print("-" * 40)
    stats = [
        ["Total Orders Tracked", total],
        ["Successful Bids", successful_bids],
        ["Successful Confirmations", successful_confirms],
        ["Total Confirmed Value", f"${total_value:.2f}"],
        ["Available", status_counts.get('available', 0)],
        ["Bid Placed", status_counts.get('bid_placed', 0)],
        ["Confirmation Pending", status_counts.get('confirmation_pending', 0)],
        ["Confirmed", status_counts.get('confirmed', 0)],
        ["Current", status_counts.get('current', 0)],
        ["Finished", status_counts.get('finished', 0)],
        ["Cancelled", status_counts.get('cancelled', 0)],
    ]
    print(tabulate(stats, tablefmt="simple"))


def show_recent_orders(limit=20):
    """Display the most recent orders."""
    orders = db.get_all_orders(limit)
    if not orders:
        print("\nNo orders in database yet.")
        return

    print(f"\n📋 RECENT ORDERS (last {limit})")
    print("-" * 70)
    rows = []
    for o in orders:
        deadline = o['deadline'].strftime('%m-%d %H:%M') if o.get('deadline') else 'N/A'
        price = f"${o['price']:.2f}" if o.get('price') else 'N/A'
        rows.append([
            f"#{o['order_id']}",
            (o.get('topic') or 'N/A')[:30],
            (o.get('discipline') or 'N/A')[:15],
            o.get('status', 'N/A'),
            price,
            deadline,
        ])
    print(tabulate(rows, headers=["Order ID", "Topic", "Discipline", "Status", "Price", "Deadline"],
                   tablefmt="simple"))


def show_notifications(limit=10):
    """Display recent notifications."""
    conn = db.get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM notifications ORDER BY sent_at DESC LIMIT %s", (limit,)
    )
    notifs = cursor.fetchall()
    cursor.close()
    conn.close()

    if not notifs:
        print("\nNo notifications sent yet.")
        return

    print(f"\n🔔 RECENT NOTIFICATIONS (last {limit})")
    print("-" * 70)
    rows = []
    for n in notifs:
        rows.append([
            f"#{n.get('order_id', 'N/A')}",
            n.get('channel', ''),
            '✓' if n.get('success') else '✗',
            n['sent_at'].strftime('%m-%d %H:%M') if n.get('sent_at') else 'N/A',
        ])
    print(tabulate(rows, headers=["Order ID", "Channel", "Status", "Sent At"],
                   tablefmt="simple"))


def show_agent_log(limit=10):
    """Display recent agent log entries."""
    conn = db.get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM agent_log ORDER BY logged_at DESC LIMIT %s", (limit,)
    )
    logs = cursor.fetchall()
    cursor.close()
    conn.close()

    if not logs:
        print("\nNo agent log entries yet.")
        return

    print(f"\n📝 AGENT LOG (last {limit})")
    print("-" * 70)
    rows = []
    for l in logs:
        rows.append([
            l['event_type'],
            (l.get('message') or '')[:50],
            l['logged_at'].strftime('%m-%d %H:%M:%S') if l.get('logged_at') else 'N/A',
        ])
    print(tabulate(rows, headers=["Event", "Message", "Time"], tablefmt="simple"))


def main():
    db.init_database()
    clear()
    print_header()
    show_stats()
    show_recent_orders()
    show_notifications()
    show_agent_log()
    print("\n" + "=" * 70)
    print("Run 'python3 agent.py' to start the bidding agent.")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
