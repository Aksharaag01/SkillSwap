from django.urls import path

from .api import OpportunityListView

urlpatterns = [path("opportunities/", OpportunityListView.as_view())]
