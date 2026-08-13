from django.urls import path
from . import views

urlpatterns = [
    path('dashboard', views.dashboard, name="dashboard"),
    path('attendance', views.attendance, name="attendance"),
    path('notice', views.notice, name="notice"),
    path('noticedetail/<str:id>/', views.noticedetail, name="noticedetail"),
    path('assignwork', views.assignWork, name="assignwork"),
    path('mywork', views.mywork, name="mywork"),
    path('workdetails/<int:wid>/', views.workdetails, name="workdetails"),
    path('editAW', views.assignedworklist, name="assignedworklist"),
    path('deletework/<int:wid>/', views.deletework, name="deletework"),
    path('updatework/<int:wid>/', views.updatework, name="updatework"),
    path('makeRequest', views.makeRequest, name="makeRequest"),
    path('viewRequest', views.viewRequest, name="viewRequest"),
    path('requestdetails/<int:rid>/', views.requestdetails, name="requestdetails"),
]