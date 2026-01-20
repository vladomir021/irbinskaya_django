from decouple import config

print("Тест config():")
try:
    debug_val = config("DEBUG", default=True, cast=bool)
    print("  config(DEBUG, default=True, cast=bool):", debug_val)
except Exception as e:
    print("  Ошибка:", e)

print("")
print("Тест без cast:")
try:
    debug_str = config("DEBUG", default="True")
    print('  config(DEBUG, default="True"):', debug_str)
except Exception as e:
    print("  Ошибка:", e)