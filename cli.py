"""Admin CLI - user provisioning and seeding. There is no signup/auth page in
the web app by design; identities are created here and picked from the role
switcher's dropdown.

Usage:
    python cli.py seed
    python cli.py create-user --role patient  --name "Jane Doe" --contact jane@example.test
    python cli.py create-user --role provider --name "Dr. Lee" --contact lee@clinic.test --specialty Cardiology
    python cli.py list-users [--role patient|provider]
"""
import argparse

from app.db.connection import init_db
from app.domain import events
from app.repositories.sqlite_appointment_repository import SqliteAppointmentRepository
from app.repositories.sqlite_history_repository import SqliteHistoryRepository
from app.repositories.sqlite_lock_repository import SqliteLockRepository
from app.repositories.sqlite_notification_repository import SqliteNotificationRepository
from app.repositories.sqlite_request_repository import SqliteRequestRepository
from app.repositories.sqlite_user_repository import SqliteUserRepository
from app.services import history_listener
from app.services.appointment_service import AppointmentService
from app.services.user_service import UserService


def _wire():
    events.subscribe(history_listener.on_appointment_event)
    user_service = UserService(SqliteUserRepository())
    appointment_service = AppointmentService(
        SqliteRequestRepository(), SqliteLockRepository(), SqliteAppointmentRepository(),
        SqliteHistoryRepository(), SqliteNotificationRepository(),
    )
    return user_service, appointment_service


def cmd_seed(args: argparse.Namespace) -> None:
    init_db()
    user_service, appointment_service = _wire()

    providers = [
        user_service.create_provider("Dr. Amara Lee", "General Practice", "amara.lee@clinic.test"),
        user_service.create_provider("Dr. Ravi Shah", "Cardiology", "ravi.shah@clinic.test"),
    ]
    patients = [
        user_service.create_patient("John Doe", "john.doe@example.test"),
        user_service.create_patient("Priya Nair", "priya.nair@example.test"),
        user_service.create_patient("Sam Okafor", "sam.okafor@example.test"),
    ]
    seed_requests = [
        (patients[0], providers[0], "Checkup", "2026-08-12T14:00:00", "Annual checkup"),
        (patients[1], providers[0], "Follow-up", "2026-08-13T10:30:00", "Follow-up on bloodwork"),
        (patients[2], providers[1], "Consultation", "2026-08-14T09:00:00", "Chest pain evaluation"),
    ]
    for patient, provider, appt_type, start_at, reason in seed_requests:
        appointment_service.create_request(
            patient_id=patient.id, provider_id=provider.id, appointment_type=appt_type,
            requested_start_at=start_at, duration_minutes=30, reason=reason,
        )

    print(f"Seeded {len(providers)} providers, {len(patients)} patients, {len(seed_requests)} requests.")
    print("Providers:", ", ".join(f"#{p.id} {p.name}" for p in providers))
    print("Patients: ", ", ".join(f"#{p.id} {p.name}" for p in patients))


def cmd_create_user(args: argparse.Namespace) -> None:
    init_db()
    user_service, _ = _wire()
    if args.role == "patient":
        user = user_service.create_patient(args.name, args.contact)
    else:
        user = user_service.create_provider(args.name, args.specialty or "", args.contact)
    print(f"Created {args.role} #{user.id}: {user.name} ({user.contact})")


def cmd_list_users(args: argparse.Namespace) -> None:
    init_db()
    user_service, _ = _wire()
    if args.role in (None, "patient"):
        for u in user_service.list_patients():
            print(f"patient  #{u.id}: {u.name} ({u.contact})")
    if args.role in (None, "provider"):
        for u in user_service.list_providers():
            print(f"provider #{u.id}: {u.name} ({u.contact})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Patient Portal admin CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("seed", help="Create baseline mock providers/patients/requests").set_defaults(func=cmd_seed)

    create_user = sub.add_parser("create-user", help="Create a patient or provider")
    create_user.add_argument("--role", choices=["patient", "provider"], required=True)
    create_user.add_argument("--name", required=True)
    create_user.add_argument("--contact", required=True)
    create_user.add_argument("--specialty", default=None, help="Provider only")
    create_user.set_defaults(func=cmd_create_user)

    list_users = sub.add_parser("list-users", help="List patients and/or providers")
    list_users.add_argument("--role", choices=["patient", "provider"], default=None)
    list_users.set_defaults(func=cmd_list_users)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
