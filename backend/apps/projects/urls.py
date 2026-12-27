from django.urls import path

from . import api

ONE = "projects/<uuid:pk>/"

urlpatterns = [
    path("projects/", api.ProjectListView.as_view()),
    path(ONE, api.ProjectDetailView.as_view()),
    path(f"{ONE}status/", api.ProjectStatusView.as_view()),
    path(f"{ONE}join/", api.JoinView.as_view()),
    path(f"{ONE}invite/", api.InviteView.as_view()),
    path(f"{ONE}leave/", api.LeaveView.as_view()),
    path(f"{ONE}invitations/", api.ProjectInvitationsView.as_view()),
    path(f"{ONE}suggestions/", api.SuggestionsView.as_view()),
    path(f"{ONE}members/<uuid:member_id>/", api.MemberView.as_view()),
    path(f"{ONE}milestones/", api.MilestoneListView.as_view()),
    path(f"{ONE}milestones/<uuid:milestone_id>/", api.MilestoneDetailView.as_view()),
    path(f"{ONE}contributions/", api.ContributionListView.as_view()),
    path(f"{ONE}contributions/<uuid:contribution_id>/", api.ContributionDetailView.as_view()),
    path(f"{ONE}contributions/<uuid:contribution_id>/confirm/", api.ContributionConfirmView.as_view()),
    path("project-invitations/", api.MyInvitationsView.as_view()),
    *[
        path(f"project-invitations/<uuid:pk>/{action}/", api.InvitationActionView.as_view(verb=action))
        for action in ("accept", "reject", "cancel")
    ],
]
