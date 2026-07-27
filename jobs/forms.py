from django import forms

from accounts.forms import BH_CITY_CHOICES, BH_STATE_CHOICES, DEFAULT_CITY, DEFAULT_STATE

from .models import Application, Job


class JobForm(forms.ModelForm):
    """Cadastro simples de freela em BH — valor = diária."""

    city = forms.ChoiceField(label="Cidade", choices=BH_CITY_CHOICES, initial=DEFAULT_CITY)
    state = forms.ChoiceField(label="Estado", choices=BH_STATE_CHOICES, initial=DEFAULT_STATE)
    salary_min = forms.DecimalField(
        label="Diária (R$)",
        min_value=0,
        max_digits=12,
        decimal_places=2,
        help_text="Quanto paga por diária do freelancer.",
    )

    class Meta:
        model = Job
        fields = (
            "title",
            "category",
            "description",
            "city",
            "state",
            "modality",
            "salary_min",
            "status",
        )
        labels = {
            "title": "Título do serviço",
            "category": "Categoria",
            "description": "Descrição do serviço",
            "modality": "Modalidade",
            "status": "Status",
        }
        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Descreva o serviço que precisa..."}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["modality"].choices = [
            (Job.Modality.PRESENCIAL, "Presencial"),
            (Job.Modality.REMOTO, "Remoto"),
            (Job.Modality.HIBRIDO, "Híbrido"),
        ]
        if not self.instance.pk:
            self.fields["modality"].initial = Job.Modality.PRESENCIAL
            self.fields["city"].initial = DEFAULT_CITY
            self.fields["state"].initial = DEFAULT_STATE

    def clean_city(self):
        return DEFAULT_CITY

    def clean_state(self):
        return DEFAULT_STATE

    def save(self, commit=True):
        job = super().save(commit=False)
        job.city = DEFAULT_CITY
        job.state = DEFAULT_STATE
        job.job_type = Job.JobType.FREELA
        job.salary_max = None
        if commit:
            job.save()
        return job


class JobSearchForm(forms.Form):
    q = forms.CharField(label="Buscar serviço", required=False)
    category = forms.ModelChoiceField(
        label="Categoria", queryset=None, required=False, empty_label="Todas"
    )
    modality = forms.ChoiceField(
        label="Modalidade",
        choices=[("", "Todas")] + list(Job.Modality.choices),
        required=False,
    )

    def __init__(self, *args, **kwargs):
        from .models import Category

        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.all()


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ("cover_letter",)
        widgets = {
            "cover_letter": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Apresente sua proposta..."}
            )
        }
