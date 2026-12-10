"""
Organ Master Matrix - 49 Organ ve Hücresel Matris Veritabanı
"""

class OrganData:
    def __init__(self, name, frequency, category):
        self.name = name
        self.frequency = frequency
        self.category = category

class OrganMasterMatrix:
    def __init__(self):
        self.organs = {
            "Heart": OrganData("Heart", 9.5, "Kardiyovasküler"),
            "Brain": OrganData("Brain", 10.2, "Nörolojik"),
            "Lungs": OrganData("Lungs", 7.2, "Solunum"),
            "Liver": OrganData("Liver", 6.8, "Metabolik"),
            "Kidneys": OrganData("Kidneys", 5.9, "Üriner"),
            "Stomach": OrganData("Stomach", 4.5, "Sindirim"),
            "Intestines": OrganData("Intestines", 4.1, "Sindirim"),
            "Pancreas": OrganData("Pancreas", 5.2, "Endokrin"),
            "Spleen": OrganData("Spleen", 6.0, "İmmün"),
            "Gallbladder": OrganData("Gallbladder", 5.5, "Sindirim"),
            "Bladder": OrganData("Bladder", 4.8, "Üriner"),
            "Heart_Valve": OrganData("Heart_Valve", 9.1, "Kardiyovasküler"),
            "Thyroid": OrganData("Thyroid", 12.0, "Endokrin"),
            "Adrenals": OrganData("Adrenals", 13.5, "Endokrin"),
            "Pituitary": OrganData("Pituitary", 14.2, "Endokrin"),
            "Pineal_Gland": OrganData("Pineal_Gland", 15.0, "Nörolojik"),
            "Thymus": OrganData("Thymus", 8.4, "İmmün"),
            "Hypothalamus": OrganData("Hypothalamus", 11.5, "Nörolojik"),
            "Parathyroid": OrganData("Parathyroid", 11.0, "Endokrin"),
            "Blood_Cells": OrganData("Blood_Cells", 7.8, "Hematolojik"),
            "Nerve_Tissue": OrganData("Nerve_Tissue", 9.8, "Nörolojik"),
            "Bone_Tissue": OrganData("Bone_Tissue", 3.2, "İskelet"),
            "Muscle_Tissue": OrganData("Muscle_Tissue", 6.5, "Kas"),
            "Skin_Tissue": OrganData("Skin_Tissue", 5.0, "Dermal"),
            "Connective_Tissue": OrganData("Connective_Tissue", 4.3, "Doku"),
            "Cartilage": OrganData("Cartilage", 3.8, "İskelet"),
            "Adipose_Tissue": OrganData("Adipose_Tissue", 3.5, "Doku"),
            "Stem_Cells": OrganData("Stem_Cells", 16.0, "Kök Hücre"),
            "Immune_Cells": OrganData("Immune_Cells", 8.9, "İmmün"),
            "Lymph_System": OrganData("Lymph_System", 7.0, "İmmün"),
            "Cellular_Matrix": OrganData("Cellular_Matrix", 6.2, "Matriks"),
            "Epigenetic_Layer": OrganData("Epigenetic_Layer", 18.0, "Epigenetik"),
            "Vascular_System": OrganData("Vascular_System", 8.5, "Kardiyovasküler"),
            "Respiratory_Tract": OrganData("Respiratory_Tract", 6.9, "Solunum"),
            "Digestive_Tract": OrganData("Digestive_Tract", 4.6, "Sindirim"),
            "Urinary_Tract": OrganData("Urinary_Tract", 5.1, "Üriner"),
            "Central_Nervous_System": OrganData("Central_Nervous_System", 10.5, "Nörolojik"),
            "Peripheral_Nervous_System": OrganData("Peripheral_Nervous_System", 9.2, "Nörolojik"),
            "Cervical_Spine": OrganData("Cervical_Spine", 4.0, "Omurga"),
            "Thoracic_Spine": OrganData("Thoracic_Spine", 3.9, "Omurga"),
            "Lumbar_Spine": OrganData("Lumbar_Spine", 3.7, "Omurga"),
            "Sacrum_Coccyx": OrganData("Sacrum_Coccyx", 3.4, "Omurga"),
            "Skull_Cranium": OrganData("Skull_Cranium", 3.1, "İskelet"),
            "Jaw_Dental_System": OrganData("Jaw_Dental_System", 5.8, "Dental"),
            "Joints_General": OrganData("Joints_General", 4.4, "Eklem"),
            "Eyes": OrganData("Eyes", 11.2, "Duyu"),
            "Ears": OrganData("Ears", 10.8, "Duyu"),
            "Nose_Olfactory": OrganData("Nose_Olfactory", 9.6, "Duyu"),
            "Skin_Receptors": OrganData("Skin_Receptors", 7.5, "Dermal")
        }