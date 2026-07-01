from django.shortcuts import render, redirect
from django.contrib import messages
from .models import Room


def add_room(request):

    if request.method == "POST":

        room_number = request.POST.get("room_number")
        room_type = request.POST.get("room_type")
        floor = request.POST.get("floor")
        total_beds = request.POST.get("total_beds")
        available_beds = request.POST.get("available_beds")
        rent = request.POST.get("rent")

        room_image = request.FILES.get("room_image")

        if not room_number or not room_type or not floor or not total_beds or not available_beds or not rent:
            messages.error(request, "All fields except room image are required.")
            return render(request, "add_room.html")

        try:
            floor = int(floor)
            total_beds = int(total_beds)
            available_beds = int(available_beds)
            rent = int(rent)
        except ValueError:
            messages.error(request, "Floor, total beds, available beds, and rent must be numeric.")
            return render(request, "add_room.html")

        if available_beds > total_beds:
            messages.error(request, "Available beds cannot exceed total beds.")
            return render(request, "add_room.html")

        Room.objects.create(
            room_number=room_number,
            room_type=room_type,
            floor=floor,
            total_beds=total_beds,
            available_beds=available_beds,
            rent=rent,
            room_image=room_image
        )

        messages.success(request, "Room added successfully.")
        return redirect("view_rooms")

    return render(request, "add_room.html")



def view_rooms(request):

    rooms = Room.objects.all()

    return render(request,"view_rooms.html",{"rooms":rooms})



def delete_room(request,id):

    room = Room.objects.get(id=id)
    room.delete()

    return redirect("view_rooms")
  
from students.models import Student
from .models import Room

def assign_room(request):

    students = Student.objects.filter(room__isnull=True)
    rooms = Room.objects.filter(available_beds__gt=0)

    if request.method == "POST":
        student_id = request.POST.get("student")
        room_id = request.POST.get("room")

        if not student_id or not room_id:
            messages.error(request, "Please select both a student and a room.")
            return redirect("assign_room")

        try:
            student = Student.objects.get(id=student_id)
            room = Room.objects.get(id=room_id)
        except (Student.DoesNotExist, Room.DoesNotExist):
            messages.error(request, "Selected student or room does not exist.")
            return redirect("assign_room")

        if room.available_beds <= 0:
            messages.error(request, "Selected room has no available beds.")
            return redirect("assign_room")

        student.room = room
        student.save()

        room.available_beds -= 1
        room.save()

        messages.success(request, f"{student.name} has been assigned to room {room.room_number}.")
        return redirect("view_rooms")

    context = {
        "students": students,
        "rooms": rooms,
    }

    return render(request, "assign_room.html", context)
  
def room_members(request,id):

    students = Student.objects.filter(room_id=id)

    return render(request,"room_members.html",{"students":students})
  
def vacate_room(request,id):

    student = Student.objects.get(id=id)

    room = student.room

    if room:

        room.available_beds += 1
        room.save()

        student.room = None
        student.save()

    return redirect("view_rooms")