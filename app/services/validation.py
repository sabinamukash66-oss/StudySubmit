"""Localized validation messages that never expose submitted inputs or raw validator errors."""

FIELD_NAMES = {
    "email": "Электрондық пошта",
    "name": "Аты-жөні",
    "group_id": "Оқу тобы",
    # This value is a translated field label shown in validation errors.
    "password": "Құпиясөз",  # nosec B105
    "score": "Жалпы балл",
    "completion": "Тапсырманың толық орындалуы",
    "accuracy": "Жауаптың дұрыстығы",
    "quality": "Жұмыстың сапасы",
    "timeliness": "Уақытында тапсыру",
    "title": "Тапсырма атауы",
    "description": "Сипаттама",
    "subject_id": "Пән",
    "deadline": "Дедлайн",
    "status": "Күй",
    "comment": "Пікір",
    "file": "Файл",
}
VALUE_MESSAGES = {
    "Құпиясөз кемінде 12 таңбадан тұруы керек",
    "Құпиясөзде кемінде 6 түрлі таңба болуы керек",
    "Құпиясөзге әріп пен сан немесе арнайы таңба қосыңыз",
    "Жалпы балды немесе төрт критерийдің балын енгізіңіз",
    "Қайта орындау себебін түсіндіріңіз",
    "Уақыт белдеуін көрсетіңіз",
}


def describe_validation(entry):
    path = entry["loc"]
    field = path[-1] if len(path) > 1 else None
    label = FIELD_NAMES.get(field, "Өріс")
    code = entry["type"]
    context = entry.get("ctx", {})
    if code == "missing":
        return f"{label} міндетті түрде толтырылуы керек"
    if code == "string_pattern_mismatch" and field == "email":
        return "Электрондық поштаны дұрыс пішімде енгізіңіз"
    if code == "string_too_short":
        if field == "password" and context.get("min_length") == 1:
            return "Құпиясөзді енгізіңіз"
        return f"{label} кемінде {context['min_length']} таңбадан тұруы керек"
    if code == "string_too_long":
        return f"{label} {context['max_length']} таңбадан аспауы керек"
    if code in {"int_type", "int_parsing"}:
        return f"{label} бүтін сан болуы керек"
    if code == "greater_than_equal":
        return f"{label} кемінде {context['ge']} болуы керек"
    if code == "less_than_equal":
        return f"{label} {context['le']} мәнінен аспауы керек"
    if code == "value_error":
        message = str(context.get("error"))
        if message in VALUE_MESSAGES:
            return message
    return f"{label} мәні жарамсыз" if field is not None else "Енгізілген деректерді тексеріңіз"
