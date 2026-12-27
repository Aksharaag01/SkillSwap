from django.urls import path

from . import api

urlpatterns = [
    path("skill-categories/", api.SkillCategoryListView.as_view()),
    path("skills/", api.SkillListView.as_view()),
    path("profile/skills/", api.MySkillsView.as_view()),
    path("profile/skills/<uuid:pk>/", api.MySkillDetailView.as_view()),
    path("assessments/<uuid:skill_id>/", api.AssessmentView.as_view()),
]
