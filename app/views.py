from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import login, logout, authenticate
from django.core.mail import send_mail
from django.contrib import messages
from django.contrib.auth.models import User
from joblib import load
import pandas as pd
import random

# Load the trained model and scaler
model = load('./savedModels/new_model.joblib')
scaler = load('./savedModels/new_scaler.joblib')

# List of all the columns after One-Hot Encoding in the model
all_columns = [
'Nitrogen', 'Phosphorus', 'Potassium', 'pH', 'Rainfall', 'Temperature', 'Soil_color_Black', 'Soil_color_Dark Brown', 'Soil_color_Light Brown', 'Soil_color_Medium Brown', 'Soil_color_Red', 'Soil_color_Red ', 'Soil_color_Reddish Brown', 'Crop_Cotton', 'Crop_Ginger', 'Crop_Gram', 'Crop_Grapes', 'Crop_Groundnut', 'Crop_Jowar', 'Crop_Maize', 'Crop_Masoor', 'Crop_Moong', 'Crop_Rice', 'Crop_Soybean', 'Crop_Sugarcane', 'Crop_Tur', 'Crop_Turmeric', 'Crop_Urad', 'Crop_Wheat'
]

def uhome(request):
    if request.user.is_authenticated:
        if request.method == "POST":
            # Collect inputs from the form
            color = request.POST.get("color")
            nitrogen = int(request.POST.get("nitrogen"))
            phosphorus = int(request.POST.get("phosphorus"))
            potassium = int(request.POST.get("potassium"))
            ph = float(request.POST.get("ph"))
            rainfall = int(request.POST.get("rainfall"))
            temperature = int(request.POST.get("temperature"))
            crop = request.POST.get("crop")

            # Create a DataFrame with the input data
            data = pd.DataFrame([[nitrogen, phosphorus, potassium, ph, rainfall, temperature, color, crop]], 
                                columns=['Nitrogen', 'Phosphorus', 'Potassium', 'pH', 'Rainfall', 'Temperature', 'Soil_color', 'Crop'])

            # One-Hot Encoding for the input data
            data_encoded = pd.get_dummies(data, columns=['Soil_color', 'Crop'])

            # Reindex to match the training data's columns (fill missing columns with 0)
            data_encoded = data_encoded.reindex(columns=all_columns, fill_value=0)

            # Scale the numerical features
            data_scaled = scaler.transform(data_encoded)

            # Make the prediction
            pred = model.predict(data_scaled)
            msg = f"Your Fertilizer recommendation is {pred[0]}"
            return render(request, "home.html", {"msg": msg})
        else:
            # When no POST request, render the home page without prediction
            return render(request, "home.html")
    else:
        # Redirect to login page if the user is not authenticated
        return redirect("ulogin")

 

def usignup(request):
    if request.method == 'POST':
        email = request.POST.get('un')  # Always get the email
        otp = request.POST.get('otp')  # OTP input (if present)
        password1 = request.POST.get('pw1')  # Password
        password2 = request.POST.get('pw2')  # Confirm Password

        # Check if user already exists
        if User.objects.filter(username=email).exists():
            message = 'User with this email already exists!'
            return render(request, 'signup.html', {"message": message})

        # Handle Change Email Request
        if 'change_email' in request.POST:
            # Clear session OTP and email
            request.session.pop('otp', None)
            request.session.pop('email', None)
            return render(request, 'signup.html')

        # Handle OTP Generation Request
        if 'generate_otp' in request.POST:
            generated_otp = random.randint(1000, 9999)  # Generate a 4-digit OTP
            request.session['otp'] = str(generated_otp)
            request.session['email'] = email  # Store the email

            # Send OTP via email
            send_mail(
                'Your OTP Code',
                f'Your OTP code is {generated_otp}',
                'from@example.com',  # Use a valid email
                [email],
                fail_silently=False,
            )

            messages.success(request, f'OTP sent to {email}')
            return render(request, 'signup.html', {"message": ""})  # Clear message

        # Handle Final Registration After OTP Verification
        if 'register' in request.POST:
            saved_otp = request.session.get('otp')  # Retrieve OTP from session
            saved_email = request.session.get('email')  # Retrieve email from session

            # Debugging output
            print(f"Received OTP: {otp}, Saved OTP: {saved_otp}")
            print(f"Received Email: {email}, Saved Email: {saved_email}")

            # Verify OTP and Email
            if str(otp) == saved_otp and email == saved_email:
                # Check if passwords match
                if password1 == password2:
                    # Create the new user if everything is correct
                    user = User.objects.create_user(username=email, password=password1)
                    user.save()
                    messages.success(request, 'Account created successfully!')
                    request.session.pop('otp', None)  # Clear OTP after registration
                    request.session.pop('email', None)  # Clear email after registration
                    return redirect('ulogin')  # Redirect to login page after success
                else:
                    # Handle mismatched passwords
                    message = 'Passwords do not match!'
                    return render(request, "signup.html", {"message": message})
            else:
                # Handle invalid OTP or email
                message = 'Invalid OTP or Email!'
                return render(request, "signup.html", {"message": message})

    else:
        return render(request, 'signup.html', {"message": ""})

def ulogin(request):
    if request.user.is_authenticated:
        return redirect("uhome")
    elif request.method == "POST":
        un = request.POST.get("un")
        pw = request.POST.get("pw")
        usr = authenticate(username=un, password=pw)
        if usr is not None:
            login(request, usr)
            return redirect("uhome")
        else :
            msg = "invald username/password"
            return render(request, "login.html", {"msg":msg})     
    else :
        return render(request, "login.html")
def ulogout(request):
    logout(request)
    return redirect("ulogin")

def ucp(request):
    if not request.user.is_authenticated:
        return redirect("ulogin")

    message = ""

    if request.method == "POST":
        # Check if OTP generation is requested
        if 'generate_otp' in request.POST:
            email = request.user.username  # Use the logged-in user's email
            generated_otp = random.randint(1000, 9999)  # Generate a 4-digit OTP
            request.session['otp'] = str(generated_otp)
            request.session['email'] = email  # Store email in session
            
            # Send OTP via email
            try:
                send_mail(
                    'Your OTP Code',
                    f'Your OTP code is {generated_otp}',
                    'from@example.com',  # Use a valid email address
                    [email],
                    fail_silently=False,
                )
                messages.success(request, f'OTP sent to {email}')
            except Exception as e:
                messages.error(request, 'Failed to send OTP. Please try again.')
                print(f"Error sending email: {e}")

            return render(request, "cp.html", {"message": message})

        # Handle password change
        elif 'register' in request.POST:  # Change 'change_password' to 'register' to match your form
            pw1 = request.POST.get("pw1")  # New Password
            pw2 = request.POST.get("pw2")  # Confirm New Password
            otp = request.POST.get("otp")   # Get the OTP entered by the user
            
            # Check if both passwords are provided
            if not pw1 or not pw2:
                message = "Both password fields are required."
            elif not otp or otp != request.session.get('otp'):
                message = "Invalid OTP. Please check your email and try again."
            elif pw1 == pw2:
                try:
                    usr = User.objects.get(username=request.user.username)
                    usr.set_password(pw1)  # Set new password
                    usr.save()  # Save the user instance
                    messages.success(request, "Password changed successfully!")
                    return redirect("ulogin")  # Redirect to login after success
                except User.DoesNotExist:
                    message = "User not found. Please try again."
            else:
                message = "Passwords did not match."

    return render(request, "cp.html", {"message": message})


def forgetpassword(request):
    message = ""

    if request.method == "POST":
        if 'generate_otp' in request.POST:
            email = request.POST.get("un")
            if email:
                # Generate OTP and send it to the provided email
                generated_otp = random.randint(1000, 9999)
                request.session['otp'] = str(generated_otp)
                request.session['email'] = email
                
                # Send email logic here (you would typically send the OTP to the user's email)
                # ...
                
                message = f'OTP sent to {email}'
            else:
                message = "Email is required."

        elif 'register' in request.POST:
            otp = request.POST.get("otp")
            pw1 = request.POST.get("pw1")
            pw2 = request.POST.get("pw2")

            # Check if the OTP matches and if the passwords match
            if otp == request.session.get('otp') and pw1 == pw2:
                # Password change logic here (update user's password in the database)
                # ...
                message = "Password changed successfully!"
                # Clear session
                del request.session['otp']
                del request.session['email']
                return redirect('login')  # Redirect to login or a different page after success
            else:
                message = "Invalid OTP or passwords do not match."

        elif 'change_email' in request.POST:
            new_email = request.POST.get("un")
            if new_email:
                # Logic to change the email address in the database
                request.session['email'] = new_email  # Update the email in the session
                message = f"Email changed to {new_email} successfully!"
            else:
                message = "New email is required."

    return render(request, "forgetpassword.html", {"message": message})