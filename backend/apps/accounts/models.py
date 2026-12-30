from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone


mobile_validator = RegexValidator(
    regex=r'^[0-9]{10,15}$',
    message='Enter a valid 10 to 15 digit mobile number.',
)


class UserRole(models.TextChoices):
    STATE_ADMIN = 'state_admin', 'State / Super Admin'
    DISTRICT_ASSOC = 'district_assoc', 'District Association'
    LOCAL_ASSOC = 'local_assoc', 'Local Association'
    SCHOOL = 'school', 'School / College'
    MEMBER = 'member', 'Member'


class UserManager(BaseUserManager):
    def create_user(self, mobile_number, password=None, **extra_fields):
        if not mobile_number:
            raise ValueError('Mobile number is required.')
        mobile_number = str(mobile_number).strip()
        user = self.model(mobile_number=mobile_number, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, mobile_number, password=None, **extra_fields):
        extra_fields.setdefault('role', UserRole.STATE_ADMIN)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        return self.create_user(mobile_number, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    mobile_number = models.CharField(
        max_length=15,
        unique=True,
        validators=[mobile_validator],
    )
    full_name = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.MEMBER,
        db_index=True,
    )

    district_association = models.ForeignKey(
        'masters.DistrictAssociation',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
    )
    local_association = models.ForeignKey(
        'masters.LocalAssociation',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
    )
    school = models.ForeignKey(
        'masters.School',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
    )

    is_active = models.BooleanField(default=True, db_index=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = 'mobile_number'
    REQUIRED_FIELDS = ['full_name']

    class Meta:
        db_table = 'users'
        ordering = ['full_name']

    def __str__(self):
        return f'{self.full_name} ({self.mobile_number} - {self.get_role_display()})'

    @property
    def is_state_admin(self):
        return self.role == UserRole.STATE_ADMIN or self.is_superuser

    @property
    def is_admin_role(self):
        return self.role in {
            UserRole.STATE_ADMIN,
            UserRole.DISTRICT_ASSOC,
            UserRole.LOCAL_ASSOC,
            UserRole.SCHOOL,
        } or self.is_superuser

    @property
    def linked_record_id(self):
        if self.role == UserRole.DISTRICT_ASSOC and self.district_association_id:
            return self.district_association_id
        if self.role == UserRole.LOCAL_ASSOC and self.local_association_id:
            return self.local_association_id
        if self.role == UserRole.SCHOOL and self.school_id:
            return self.school_id
        if self.role == UserRole.MEMBER and hasattr(self, 'member_profile'):
            return self.member_profile.pk
        return self.pk
