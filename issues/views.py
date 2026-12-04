import json
from datetime import datetime

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from issues.models import (
    VALID_STATUSES,
    CriticalIssue,
    Issue,
    LowPriorityIssue,
    Reporter,
)


# helper functions

def read_json(path):
    # returns [] if the file is missing or empty
    try:
        with open(path, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def write_json(path, records):
    with open(path, "w") as f:
        json.dump(records, f, indent=2)


def parse_body(request):
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError("Invalid JSON body")
    if not isinstance(data, dict):
        raise ValueError("Request body must be a JSON object")
    return data


def check_required(data, fields):
    for field in fields:
        if field not in data:
            raise ValueError(f"Missing field: {field}")


def to_int(value, field_name):
    # True/False would pass int(), so check for bool first
    if isinstance(value, bool):
        raise ValueError(f"{field_name} must be an integer")
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} must be an integer")


def find_by_id(records, record_id):
    for record in records:
        if record["id"] == record_id:
            return record
    return None


def error(message, status):
    return JsonResponse({"error": message}, status=status)


# /api/reporters/

@csrf_exempt  # so POST works from Postman without a CSRF token
def reporters(request):
    if request.method == "GET":
        return get_reporters(request)
    if request.method == "POST":
        return create_reporter(request)
    return error("Method not allowed", 405)


def get_reporters(request):
    all_reporters = read_json(settings.REPORTERS_FILE)

    # ?id=1 returns one reporter
    reporter_id = request.GET.get("id")
    if reporter_id is not None:
        try:
            reporter_id = to_int(reporter_id, "id")
        except ValueError as e:
            return error(str(e), 400)
        reporter = find_by_id(all_reporters, reporter_id)
        if reporter is None:
            return error("Reporter not found", 404)
        return JsonResponse(reporter, status=200)

    # safe=False is needed to return a list
    return JsonResponse(all_reporters, safe=False, status=200)


def create_reporter(request):
    try:
        data = parse_body(request)
        check_required(data, ["id", "name", "email", "team"])
        new_id = to_int(data["id"], "id")

        reporter = Reporter(
            id=new_id,
            name=data["name"],
            email=data["email"],
            team=data["team"],
        )
        reporter.validate()

        all_reporters = read_json(settings.REPORTERS_FILE)
        if find_by_id(all_reporters, new_id) is not None:
            raise ValueError(f"Reporter with id {new_id} already exists")
    except ValueError as e:
        return error(str(e), 400)

    all_reporters.append(reporter.to_dict())
    write_json(settings.REPORTERS_FILE, all_reporters)
    return JsonResponse(reporter.to_dict(), status=201)


# /api/issues/

@csrf_exempt
def issues(request):
    if request.method == "GET":
        return get_issues(request)
    if request.method == "POST":
        return create_issue(request)
    return error("Method not allowed", 405)


def get_issues(request):
    all_issues = read_json(settings.ISSUES_FILE)

    # ?id=1 returns one issue
    issue_id = request.GET.get("id")
    if issue_id is not None:
        try:
            issue_id = to_int(issue_id, "id")
        except ValueError as e:
            return error(str(e), 400)
        issue = find_by_id(all_issues, issue_id)
        if issue is None:
            return error("Issue not found", 404)
        return JsonResponse(issue, status=200)

    # ?status=open filters by status
    status = request.GET.get("status")
    if status is not None:
        if status not in VALID_STATUSES:
            return error(f"Status must be one of: {', '.join(VALID_STATUSES)}", 400)
        filtered = [i for i in all_issues if i["status"] == status]
        return JsonResponse(filtered, safe=False, status=200)

    return JsonResponse(all_issues, safe=False, status=200)


def create_issue(request):
    try:
        data = parse_body(request)
        check_required(data, ["id", "title", "description", "status", "priority", "reporter_id"])
        new_id = to_int(data["id"], "id")
        reporter_id = to_int(data["reporter_id"], "reporter_id")

        # choose the class based on priority
        if data["priority"] == "critical":
            issue_class = CriticalIssue
        elif data["priority"] == "low":
            issue_class = LowPriorityIssue
        else:
            issue_class = Issue

        issue = issue_class(
            id=new_id,
            title=data["title"],
            description=data["description"],
            status=data["status"],
            priority=data["priority"],
            reporter_id=reporter_id,
            created_at=str(datetime.now()),
        )
        issue.validate()

        # reporter has to exist before we add an issue for them
        if find_by_id(read_json(settings.REPORTERS_FILE), reporter_id) is None:
            raise ValueError(f"Reporter with id {reporter_id} does not exist")

        all_issues = read_json(settings.ISSUES_FILE)
        if find_by_id(all_issues, new_id) is not None:
            raise ValueError(f"Issue with id {new_id} already exists")
    except ValueError as e:
        return error(str(e), 400)

    all_issues.append(issue.to_dict())
    write_json(settings.ISSUES_FILE, all_issues)

    # add the describe() message to the response (not saved to the file)
    response_data = issue.to_dict()
    response_data["message"] = issue.describe()
    return JsonResponse(response_data, status=201)
