# employee/models.py
from django.db import models
from Main.models import CustomUser  # Import CustomUser from the Main app


# Proxy model for employees (inherits CustomUser but adds employee-specific filtering)
class Employee(CustomUser):
    class Meta:
        proxy = True  # This model does not create a new table
        verbose_name = "Employee"
        verbose_name_plural = "Employees"

    def __str__(self):
        return self.username


# EmployeeActivity model (tracks activities for employees only)
class EmployeeActivity(models.Model):
    ACTION_CHOICES = [
        ('signup', 'Signup'),
        ('login', 'Login'),
        ('create_bus', 'Created Bus Route'),
        ('update_bus', 'Updated Bus Route'),
        ('delete_bus', 'Deleted Bus Route'),
        ('create_train', 'Created Train Route'),
        ('update_train', 'Updated Train Route'),
        ('delete_train', 'Deleted Train Route'),
        ('create_launch', 'Created Launch Route'),
        ('update_launch', 'Updated Launch Route'),
        ('delete_launch', 'Deleted Launch Route'),
        ('create_air', 'Created Air Route'),
        ('update_air', 'Updated Air Route'),
        ('delete_air', 'Deleted Air Route'),
        ('ban_user', 'Banned User'),
        ('unban_user', 'Unbanned User'),
    ]
    # Use Employee model as the foreign key, assuming only employees should have this activity
    employee = models.ForeignKey('Employee', on_delete=models.CASCADE)  # Should link to Employee directly
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    timestamp = models.DateTimeField(auto_now_add=True)
    description = models.CharField(max_length=255, blank=True, null=True)  # Additional details

    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Employee Activity"
        verbose_name_plural = "Employee Activities"

    def __str__(self):
        return f"{self.employee.username} - {self.action} - {self.timestamp}"
