from django import forms
from django.core.validators import RegexValidator
from django.forms import inlineformset_factory
from django.utils import timezone

from .models import Booking, Passenger, Station, TrainClass


class TrainSearchForm(forms.Form):
    source = forms.ModelChoiceField(
        queryset=Station.objects.order_by("code"),
        label="From Station",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    destination = forms.ModelChoiceField(
        queryset=Station.objects.order_by("code"),
        label="To Station",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    journey_date = forms.DateField(
        label="Journey Date",
        widget=forms.DateInput(
            attrs={
                "type": "date",
                "class": "form-control",
            }
        ),
    )
    class_type = forms.ChoiceField(
        choices=[("", "All Classes")] + list(TrainClass.CLASS_CHOICES),
        required=False,
        label="Class",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["journey_date"].widget.attrs["min"] = timezone.localdate().isoformat()

    def clean_journey_date(self):
        journey_date = self.cleaned_data["journey_date"]
        if journey_date < timezone.localdate():
            raise forms.ValidationError("Past date ke liye train search nahi ho sakti.")
        return journey_date

    def clean(self):
        cleaned_data = super().clean()
        source = cleaned_data.get("source")
        destination = cleaned_data.get("destination")

        if source and destination and source == destination:
            self.add_error(
                "destination",
                "Source aur destination station same nahi ho sakte.",
            )
        return cleaned_data


class PassengerForm(forms.ModelForm):
    class Meta:
        model = Passenger
        fields = ["name", "age", "gender", "berth_preference"]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Passenger full name",
                }
            ),
            "age": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 1,
                    "max": 120,
                }
            ),
            "gender": forms.Select(attrs={"class": "form-select"}),
            "berth_preference": forms.Select(attrs={"class": "form-select"}),
        }

    def clean_age(self):
        age = self.cleaned_data.get("age")
        if age is not None and not (1 <= age <= 120):
            raise forms.ValidationError("Age 1 se 120 ke beech honi chahiye.")
        return age


class BasePassengerFormSet(forms.BaseInlineFormSet):
    def clean(self):
        super().clean()
        active_passengers = 0

        for form in self.forms:
            data = getattr(form, "cleaned_data", None) or {}
            if data.get("DELETE"):
                continue
            if data.get("name") and data.get("age"):
                active_passengers += 1

        if active_passengers == 0:
            raise forms.ValidationError("Kam se kam 1 passenger ki detail zaroori hai.")


PassengerFormSet = inlineformset_factory(
    Booking,
    Passenger,
    form=PassengerForm,
    formset=BasePassengerFormSet,
    extra=1,
    min_num=1,
    validate_min=True,
    max_num=6,
    validate_max=True,
    can_delete=True,
)


class PNRCheckForm(forms.Form):
    pnr = forms.CharField(
        label="PNR Number",
        max_length=10,
        strip=True,
        validators=[
            RegexValidator(
                regex=r"^\d{10}$",
                message="PNR exactly 10 digits ka numeric number hona chahiye.",
            )
        ],
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "10-digit PNR enter karein",
                "inputmode": "numeric",
                "pattern": r"\d{10}",
                "maxlength": "10",
            }
        ),
    )

    def clean_pnr(self):
        pnr = self.cleaned_data["pnr"].strip()
        if not pnr.isdigit() or len(pnr) != 10:
            raise forms.ValidationError("Invalid PNR: sirf 10 digits allowed hain.")
        return pnr