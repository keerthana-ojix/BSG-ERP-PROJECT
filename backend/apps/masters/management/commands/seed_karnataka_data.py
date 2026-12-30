from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.core.models import ApprovalStatus
from apps.masters.models import (
    City, Designation, District, DistrictAssociation, EducationType,
    Group, LocalAssociation, School, State, Subject,
)


KARNATAKA_DISTRICTS = [
    ('Bagalkot', 'Bagalkot'),
    ('Ballari', 'Ballari'),
    ('Belagavi', 'Belagavi'),
    ('Bengaluru Rural', 'Devanahalli'),
    ('Bengaluru Urban', 'Bengaluru'),
    ('Bidar', 'Bidar'),
    ('Chamarajanagar', 'Chamarajanagar'),
    ('Chikkaballapur', 'Chikkaballapur'),
    ('Chikkamagaluru', 'Chikkamagaluru'),
    ('Chitradurga', 'Chitradurga'),
    ('Dakshina Kannada', 'Mangaluru'),
    ('Davanagere', 'Davanagere'),
    ('Dharwad', 'Hubballi-Dharwad'),
    ('Gadag', 'Gadag'),
    ('Hassan', 'Hassan'),
    ('Haveri', 'Haveri'),
    ('Kalaburagi', 'Kalaburagi'),
    ('Kodagu', 'Madikeri'),
    ('Kolar', 'Kolar'),
    ('Koppal', 'Koppal'),
    ('Mandya', 'Mandya'),
    ('Mysuru', 'Mysuru'),
    ('Raichur', 'Raichur'),
    ('Ramanagara', 'Ramanagara'),
    ('Shivamogga', 'Shivamogga'),
    ('Tumakuru', 'Tumakuru'),
    ('Udupi', 'Udupi'),
    ('Uttara Kannada', 'Karwar'),
    ('Vijayanagara', 'Hosapete'),
    ('Vijayapura', 'Vijayapura'),
    ('Yadgir', 'Yadgir'),
]

SAMPLE_SCHOOLS = [
    ('Govt High School Malleswaram', 'Bengaluru Urban', 'High School', 'GHS-BLR-01'),
    ('National Public School Indiranagar', 'Bengaluru Urban', 'High School', 'NPS-BLR-02'),
    ('St Josephs Boys High School', 'Bengaluru Urban', 'High School', 'SJB-BLR-03'),
    ('Kendriya Vidyalaya Hebbal', 'Bengaluru Urban', 'PU College', 'KV-BLR-04'),
    ('Maharaja PU College Mysuru', 'Mysuru', 'PU College', 'MPC-MYS-01'),
    ('St Philomenas High School Mysuru', 'Mysuru', 'High School', 'SPH-MYS-02'),
    ('Govt Girls High School Mysuru', 'Mysuru', 'High School', 'GGH-MYS-03'),
    ('St Aloysius High School Mangaluru', 'Dakshina Kannada', 'High School', 'SAH-DK-01'),
    ('Canara High School Urwa', 'Dakshina Kannada', 'High School', 'CHS-DK-02'),
    ('Basel Mission High School Dharwad', 'Dharwad', 'High School', 'BMH-DWD-01'),
    ('KLE Society High School Hubballi', 'Dharwad', 'High School', 'KLE-DWD-02'),
    ('St Pauls High School Belagavi', 'Belagavi', 'High School', 'SPH-BGM-01'),
    ('Govt High School Belagavi', 'Belagavi', 'High School', 'GHS-BGM-02'),
    ('Siddaganga High School Tumakuru', 'Tumakuru', 'High School', 'SHS-TMK-01'),
    ('National High School Shivamogga', 'Shivamogga', 'High School', 'NHS-SMG-01'),
    ('Bapuji High School Davanagere', 'Davanagere', 'High School', 'BHS-DVG-01'),
    ('Sharanabasaveshwara Public School Kalaburagi', 'Kalaburagi', 'High School', 'SBS-KLB-01'),
    ('MGM PU College Udupi', 'Udupi', 'PU College', 'MGM-UDP-01'),
    ('Malnad High School Hassan', 'Hassan', 'High School', 'MHS-HSN-01'),
    ('PES Public School Mandya', 'Mandya', 'High School', 'PES-MND-01'),
]


class Command(BaseCommand):
    help = 'Seed Karnataka State, all 31 Districts, Cities, Lookup Masters, Associations, and 20 Schools.'

    def handle(self, *args, **options):
        state, _ = State.objects.get_or_create(name='Karnataka', defaults={'code': 'KA'})

        for name in ['Primary School', 'High School', 'PU College', 'Degree College', 'ITI / Polytechnic']:
            EducationType.objects.get_or_create(name=name)

        for name in ['Scout Master', 'Guide Captain', 'Cub Master', 'Flock Leader', 'Rover Scout Leader', 'Ranger Leader']:
            Designation.objects.get_or_create(name=name)

        for name in ['Cubs', 'Bulbuls', 'Scouts', 'Guides', 'Rovers', 'Rangers']:
            Group.objects.get_or_create(name=name)

        for name in ['Pioneering', 'First Aid', 'Signalling', 'Camping', 'Mapping']:
            Subject.objects.get_or_create(name=name)

        district_map = {}
        city_map = {}
        da_map = {}
        la_map = {}

        for dist_name, city_name in KARNATAKA_DISTRICTS:
            dist, _ = District.objects.get_or_create(state=state, name=dist_name)
            city, _ = City.objects.get_or_create(district=dist, name=city_name)
            da, _ = DistrictAssociation.objects.get_or_create(
                district=dist,
                name=f'{dist_name} District Association',
                defaults={'code': dist_name[:3].upper() + '-DA'},
            )
            la, _ = LocalAssociation.objects.get_or_create(
                district_association=da,
                name=f'{dist_name} Central Local Association',
                defaults={
                    'code': dist_name[:3].upper() + '-LA',
                    'approval_status': ApprovalStatus.APPROVED,
                    'is_active': True,
                    'approved_at': timezone.now(),
                },
            )
            district_map[dist_name] = dist
            city_map[dist_name] = city
            da_map[dist_name] = da
            la_map[dist_name] = la

        edu_map = {e.name: e for e in EducationType.objects.all()}
        for school_name, dist_name, edu_name, code in SAMPLE_SCHOOLS:
            School.objects.get_or_create(
                name=school_name,
                local_association=la_map[dist_name],
                district_association=da_map[dist_name],
                defaults={
                    'city': city_map[dist_name],
                    'education_type': edu_map.get(edu_name),
                    'code': code,
                    'approval_status': ApprovalStatus.APPROVED,
                    'is_active': True,
                    'approved_at': timezone.now(),
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f'Seeded Karnataka: {District.objects.count()} districts, '
                f'{City.objects.count()} cities, {DistrictAssociation.objects.count()} district assocs, '
                f'{LocalAssociation.objects.count()} local assocs, {School.objects.count()} schools.'
            )
        )
