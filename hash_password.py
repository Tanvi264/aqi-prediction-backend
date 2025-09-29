from passlib.context import CryptContext

# This context MUST be the same as the one in app/main.py
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

password_to_hash = "testpassword"

# Generate the new, correct hash
hashed_password = pwd_context.hash(password_to_hash)

print("\n--- NEW PASSWORD HASH ---")
print(f"Hashed Password: {hashed_password}")
print("\nACTION: Copy the hash above and paste it into your fake_users_db in app/main.py\n")