from django import forms


class ExcelImportForm(forms.Form):
    IMPORT_CHOICES = [
        ('school', 'Schools'),
        ('unit_leader', 'Unit Leaders'),
        ('member', 'Members'),
        ('exam_result', 'Exam Results'),
    ]
    import_type = forms.ChoiceField(choices=IMPORT_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    file = forms.FileField(
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.xlsx'}),
        help_text='Upload an .xlsx Excel file.',
    )

    def clean_file(self):
        f = self.cleaned_data['file']
        if not f.name.lower().endswith('.xlsx'):
            raise forms.ValidationError('Only .xlsx Excel files are supported.')
        return f
