from app import hash_password, verify_password

original_password = "temp-pass-123"
stored_hash = hash_password(original_password)

print("STORED HASH:", stored_hash)
print("CORRECT CANDIDATE:", verify_password(stored_hash, "temp-pass-123"))
print("WRONG CANDIDATE:", verify_password(stored_hash, "something-else"))