# Copyright (c) 2025, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def get_permission_query_conditions(user):
	"""
	Return permission query conditions for FCRM Note based on user access to referenced documents.
	Users can see:
	1. Public notes (is_public = 1) - visible to all
	2. Notes linked to leads/deals they have access to
	3. Notes they created
	"""
	if not user:
		user = frappe.session.user

	if user == "Administrator":
		return ""

	conditions = []

	# Allow all public notes
	conditions.append("`tabFCRM Note`.`is_public` = 1")

	# Get all doctypes that notes can reference
	valid_doctypes = ["CRM Lead", "CRM Deal", "CRM Organization"]

	for doctype in valid_doctypes:
		# Get accessible documents for this doctype
		try:
			# Check if user has access to doctype
			if not frappe.has_permission(doctype, "read", user=user):
				continue

			# Get documents user has access to
			accessible_docs = get_accessible_docs(doctype, user)

			if accessible_docs:
				# Create condition for this doctype
				doc_list = ", ".join([f"'{doc}'" for doc in accessible_docs])
				conditions.append(
					f"(`tabFCRM Note`.`reference_doctype` = '{doctype}' "
					f"AND `tabFCRM Note`.`reference_docname` IN ({doc_list}))"
				)
		except Exception as e:
			frappe.log_error(f"Error getting permissions for {doctype}: {str(e)}")
			continue

	# Also allow users to see notes they created
	conditions.append(f"`tabFCRM Note`.`owner` = '{user}'")

	# If no conditions, return restrictive condition
	if not conditions:
		return "1=0"

	return " OR ".join([f"({cond})" for cond in conditions])


def get_accessible_docs(doctype, user):
	"""
	Get list of document names that user has access to for a given doctype.
	"""
	try:
		# Get documents assigned to user or shared with user
		docs = []

		# Get documents where user is the owner
		owned_docs = frappe.get_all(
			doctype,
			filters={"owner": user},
			pluck="name"
		)
		docs.extend(owned_docs)

		# For CRM Lead and CRM Deal, check for lead_owner/deal_owner field
		if doctype == "CRM Lead":
			assigned_docs = frappe.get_all(
				doctype,
				filters={"lead_owner": user},
				pluck="name"
			)
			docs.extend(assigned_docs)
		elif doctype == "CRM Deal":
			assigned_docs = frappe.get_all(
				doctype,
				filters={"deal_owner": user},
				pluck="name"
			)
			docs.extend(assigned_docs)

		# Get documents shared with user via DocShare
		shared_docs = frappe.get_all(
			"DocShare",
			filters={
				"share_doctype": doctype,
				"user": user
			},
			pluck="share_name"
		)
		docs.extend(shared_docs)

		# Get documents assigned to user via ToDo
		assigned_via_todo = frappe.get_all(
			"ToDo",
			filters={
				"allocated_to": user,
				"reference_type": doctype,
				"status": ["!=", "Cancelled"]
			},
			pluck="reference_name"
		)
		docs.extend(assigned_via_todo)

		# Remove duplicates and None values
		docs = list(set([d for d in docs if d]))

		return docs

	except Exception as e:
		frappe.log_error(f"Error in get_accessible_docs for {doctype}: {str(e)}")
		return []


def has_permission(doc, ptype="read", user=None):
	"""
	Check if user has permission to access a specific FCRM Note document.
	Users have access if:
	1. The note is public (is_public = 1)
	2. They are the owner of the note
	3. They have access to the referenced document
	"""
	if not user:
		user = frappe.session.user

	if user == "Administrator":
		return True

	# Public notes are accessible to everyone
	if hasattr(doc, "is_public") and doc.is_public:
		return True

	# Owner always has permission
	if doc.owner == user:
		return True

	# Check if user has permission to the referenced document
	if doc.reference_doctype and doc.reference_docname:
		try:
			# Check if user has access to the referenced document
			if frappe.has_permission(
				doc.reference_doctype,
				ptype,
				doc.reference_docname,
				user=user
			):
				return True
		except Exception as e:
			frappe.log_error(
				f"Error checking permission for {doc.reference_doctype} "
				f"{doc.reference_docname}: {str(e)}"
			)

	return False
