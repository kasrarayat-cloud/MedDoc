from django.urls import include, path

from dictation import practice as dictation_practice
from studio import api, billing_api, billing_console, bulk_api, bundle_api, console, operator, second_factor_views, views

# integrated refutation round 1, avail-0: a database that cannot be reached answers 503 wherever the request was, the
# middleware's own frames included (studio.db_unavailable); any other error is Django's own 500
handler500 = 'studio.db_unavailable.server_error'
# release 4 (lane S0): this host's 404 page, from lane CU's template (studio.views.not_found)
handler404 = 'studio.views.not_found'

urlpatterns = [
    path('', views.index, name='index'),
    path('health/', views.health, name='health'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    # Release 1's routes (RELEASE-1-SPEC 3.4) are marked R1 with their item; each view began as a stub answering
    # Django's 404 that its lane replaces. The account and session routes are on both hosts (cptstudio.urls_admin).
    path('account/', views.account_security),  # R1: B4
    path('logout/everywhere', views.logout_everywhere),  # R1: B4
    path('session/activity', views.activity_ping),  # R1: B5
    # The customer API (BUILD-SPEC 6; studio.api, its payloads studio.customer's).
    path('api/session', api.session),
    path('api/encounters', api.encounters),
    path('api/encounters/search', api.search_encounters),  # R2: R2-20 (the words in the body only)
    path('api/encounters/<uuid:encounter_id>', api.encounter_detail),
    path('api/encounters/<uuid:encounter_id>/answers', api.answers),
    path('api/encounters/<uuid:encounter_id>/decisions', api.decide),
    path('api/encounters/<uuid:encounter_id>/stop', api.stop),
    path('api/encounters/<uuid:encounter_id>/resume', api.resume),
    path('api/encounters/<uuid:encounter_id>/retry', api.retry),
    path('api/encounters/<uuid:encounter_id>/not-coded', api.not_coded),  # D572: a member's "Don't code it"
    path('api/encounters/<uuid:encounter_id>/addenda', api.addenda),  # DA-18: a note coded again with its addenda
    path('api/encounters/<uuid:encounter_id>/reports', api.create_report),
    path('api/encounters/<uuid:encounter_id>/original', api.original),
    path('api/reports/<uuid:report_id>/download', api.download_report),
    path('api/encounters/<uuid:encounter_id>/bundle', bundle_api.encounter_bundle),  # R1: D2
    path('api/members', api.members),  # R1: C4
    path('api/members/<uuid:user_id>/access', api.member_access),  # R1: C4
    path('api/practice-time-zone', api.practice_time_zone),  # DA-27: an owner sees and sets it
    # Release 4 (the lead's R4-1 to R4-6; lane S0's routes): billing, each view a stub answering 501 until its lane
    # replaces it (tests/test_route_coverage.py R4_ROUTES): the customer's (lane BS's studio.billing_api)
    path('api/billing', billing_api.summary),  # R4: member.billing
    path('api/billing/activity.csv', billing_api.activity_csv),  # R4: member.billing_download
    path('api/billing/funds-request', billing_api.funds_request),  # R4: an owner's act
    path('api/billing/method', billing_api.method),  # R4: an owner's act
    # the bulk upload (studio.bulk; its files are uploads, POST api/encounters with a batch): the practice's documents
    # waiting for their date of service or one batch's (member.list), and a person's dates and files left out (an act)
    path('api/bulk', bulk_api.bulk_list),
    path('api/bulk/dates', bulk_api.bulk_dates),
    # Dictation Studio (D446, D447; DS-10): its page and its API, every route behind dictation.access's gate, which
    # answers an unknown URL's 404 to anyone it does not admit (dictation/urls.py; lane A)
    path('', include('dictation.urls')),
    # D452: what the practice's doctors signed there and no coded document holds, for every member - so outside that gate
    path('signed/', dictation_practice.index),
    path('signed/<uuid:dictation_id>/pdf', dictation_practice.signed_file, {'fmt': 'pdf'}),
    path('signed/<uuid:dictation_id>/docx', dictation_practice.signed_file, {'fmt': 'docx'}),
    path('signed/<uuid:dictation_id>/text', dictation_practice.signed_file, {'fmt': 'text'}),
    # The platform-operator console (BUILD-SPEC 9; studio.operator): every URL answers Django's 404 to anyone without an
    # operator grant.
    path('ops/', operator.index),
    path('ops/encounters/<uuid:encounter_id>', operator.encounter_page),
    path('ops/encounters/<uuid:encounter_id>/original', operator.original),
    path('ops/encounters/<uuid:encounter_id>/reconcile', operator.reconcile),
    path('ops/encounters/<uuid:encounter_id>/retry', operator.retry),
    path('ops/encounters/<uuid:encounter_id>/content', operator.content_open),  # R1: C2
    path('ops/holds/release', operator.release_holds),
    # release 3, the kill switch (FEATURES-SPEC R3-13; D-F-36): the answer holds - their GET is the holds page and its
    # list (a recorded ops.list), their POST sets one - and the release of every standing one
    path('ops/answers/holds', operator.answer_holds),
    path('ops/answers/release', operator.release_answers),
    # The console's controls (owner direction 2026-11-22, D395; studio.console), behind the same gate.
    path('ops/people', console.people),
    path('ops/people/add', console.add_person),
    path('ops/people/<uuid:user_id>/role', console.set_role),
    path('ops/people/<uuid:user_id>/password', console.reset_password),
    path('ops/people/<uuid:user_id>/access', console.set_access),
    path('ops/people/<uuid:user_id>/unlock', console.unlock_sign_in),  # R1: B1
    path('ops/people/<uuid:user_id>/passkeys', console.remove_passkeys),
    path('ops/workspaces', console.workspaces),
    path('ops/workspaces/new', console.create_workspace),
    path('ops/workspaces/<uuid:workspace_id>', console.workspace_page),
    path('ops/workspaces/<uuid:workspace_id>/specialties', console.specialties),  # D572: add or remove a specialty
    path('ops/workspaces/<uuid:workspace_id>/practice-time-zone', console.practice_time_zone),  # DA-27
    path('ops/spending', console.spending_page),
    path('ops/spending/export.csv', console.spending_export),  # R4: lane OP's, ops.spending
    # release 4: the console's billing (lane BS's studio.billing_console)
    path('ops/billing', billing_console.index),  # R4: ops.billing
    path('ops/billing/export.csv', billing_console.export_csv),  # R4: ops.billing_export
    path('ops/billing/<uuid:workspace_id>', billing_console.account),  # R4: ops.billing_account
    path('ops/billing/<uuid:workspace_id>/bonus', billing_console.bonus),  # R4: an act
    path('ops/billing/<uuid:workspace_id>/refund', billing_console.refund),  # R4: an act
    path('ops/billing/<uuid:workspace_id>/method', billing_console.method),  # R4: an act
    path('ops/billing/<uuid:workspace_id>/payment', billing_console.payment),  # R4: an act (R4-5)
    path('ops/billing/<uuid:workspace_id>/credit-limit', billing_console.credit_limit),  # R4: an act (R4-3)
    path('ops/activity', console.activity),
    path('ops/activity/sign-ins', console.sign_ins),
    path('ops/activity/reads', console.reads),  # R1: C1
    path('ops/security', second_factor_views.keys),  # R1: B2
]
