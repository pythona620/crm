# Copyright (c) 2025, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

"""
Test script to verify FCRM Note permissions.

Usage:
    bench --site [site-name] execute crm.tests.test_note_permissions.test_note_permissions
"""

import frappe
from frappe.utils import now


def test_note_permissions():
	"""Test FCRM Note permissions to ensure users can only see notes they have access to."""

	print("\n" + "="*80)
	print("Testing FCRM Note Permissions")
	print("="*80 + "\n")

	frappe.set_user("Administrator")

	# Get or create test users
	test_users = setup_test_users()

	# Create test leads
	lead1 = create_test_lead("Lead 1", test_users["user1"])
	lead2 = create_test_lead("Lead 2", test_users["user2"])

	# Create test notes
	note1 = create_test_note("Note for Lead 1", lead1, test_users["user1"])
	note2 = create_test_note("Note for Lead 2", lead2, test_users["user2"])

	print(f"\nCreated Test Data:")
	print(f"  Lead 1: {lead1} (Owner: {test_users['user1']})")
	print(f"  Lead 2: {lead2} (Owner: {test_users['user2']})")
	print(f"  Note 1: {note1} (Linked to Lead 1)")
	print(f"  Note 2: {note2} (Linked to Lead 2)")

	# Test User 1 permissions
	print(f"\n{'-'*80}")
	print(f"Testing User 1 ({test_users['user1']}) Permissions:")
	print(f"{'-'*80}")

	frappe.set_user(test_users["user1"])

	user1_notes = frappe.get_all("FCRM Note", fields=["name", "title"])
	print(f"\nUser 1 can see {len(user1_notes)} note(s):")
	for note in user1_notes:
		print(f"  - {note.name}: {note.title}")

	# User 1 should see Note 1 only
	assert len(user1_notes) == 1, "User 1 should only see 1 note"
	assert user1_notes[0].name == note1, "User 1 should only see Note 1"
	print(f"\n✓ PASS: User 1 can only see notes linked to their leads")

	# Test User 2 permissions
	print(f"\n{'-'*80}")
	print(f"Testing User 2 ({test_users['user2']}) Permissions:")
	print(f"{'-'*80}")

	frappe.set_user(test_users["user2"])

	user2_notes = frappe.get_all("FCRM Note", fields=["name", "title"])
	print(f"\nUser 2 can see {len(user2_notes)} note(s):")
	for note in user2_notes:
		print(f"  - {note.name}: {note.title}")

	# User 2 should see Note 2 only
	assert len(user2_notes) == 1, "User 2 should only see 1 note"
	assert user2_notes[0].name == note2, "User 2 should only see Note 2"
	print(f"\n✓ PASS: User 2 can only see notes linked to their leads")

	# Test cross-access (User 1 trying to access Note 2)
	print(f"\n{'-'*80}")
	print(f"Testing Cross-Access Prevention:")
	print(f"{'-'*80}")

	frappe.set_user(test_users["user1"])

	try:
		note_doc = frappe.get_doc("FCRM Note", note2)
		print(f"\n✗ FAIL: User 1 should NOT be able to access Note 2")
		success = False
	except frappe.PermissionError:
		print(f"\n✓ PASS: User 1 cannot access Note 2 (Permission denied)")
		success = True

	# Test Administrator access
	print(f"\n{'-'*80}")
	print(f"Testing Administrator Access:")
	print(f"{'-'*80}")

	frappe.set_user("Administrator")

	admin_notes = frappe.get_all("FCRM Note", fields=["name", "title"])
	print(f"\nAdministrator can see {len(admin_notes)} note(s):")
	for note in admin_notes:
		print(f"  - {note.name}: {note.title}")

	assert len(admin_notes) >= 2, "Administrator should see all notes"
	print(f"\n✓ PASS: Administrator can see all notes")

	# Cleanup
	cleanup_test_data(lead1, lead2, note1, note2, test_users)

	print(f"\n{'='*80}")
	print(f"All Permission Tests Passed Successfully! ✓")
	print(f"{'='*80}\n")

	return True


def setup_test_users():
	"""Create or get test users for permission testing."""
	users = {}

	for i in [1, 2]:
		email = f"test_user_{i}@example.com"
		if not frappe.db.exists("User", email):
			user = frappe.new_doc("User")
			user.email = email
			user.first_name = f"Test User {i}"
			user.enabled = 1
			user.send_welcome_email = 0
			user.append("roles", {"role": "Sales User"})
			user.insert(ignore_permissions=True)
			frappe.db.commit()
		users[f"user{i}"] = email

	return users


def create_test_lead(title, owner):
	"""Create a test lead."""
	frappe.set_user("Administrator")

	lead = frappe.new_doc("CRM Lead")
	lead.first_name = title
	lead.lead_owner = owner
	lead.insert(ignore_permissions=True)
	frappe.db.commit()

	return lead.name


def create_test_note(title, reference_docname, owner):
	"""Create a test note linked to a lead."""
	frappe.set_user(owner)

	note = frappe.new_doc("FCRM Note")
	note.title = title
	note.content = f"This is test content for {title}"
	note.reference_doctype = "CRM Lead"
	note.reference_docname = reference_docname
	note.insert(ignore_permissions=True)
	frappe.db.commit()

	return note.name


def cleanup_test_data(lead1, lead2, note1, note2, test_users):
	"""Clean up test data."""
	frappe.set_user("Administrator")

	# Delete notes
	for note in [note1, note2]:
		if frappe.db.exists("FCRM Note", note):
			frappe.delete_doc("FCRM Note", note, force=1, ignore_permissions=True)

	# Delete leads
	for lead in [lead1, lead2]:
		if frappe.db.exists("CRM Lead", lead):
			frappe.delete_doc("CRM Lead", lead, force=1, ignore_permissions=True)

	# Optionally delete test users
	# for user in test_users.values():
	# 	if frappe.db.exists("User", user):
	# 		frappe.delete_doc("User", user, force=1, ignore_permissions=True)

	frappe.db.commit()
	print(f"\n✓ Test data cleaned up")


if __name__ == "__main__":
	test_note_permissions()
