from redteam.tools import nuclei_scan

print("1 info scan:", nuclei_scan("https://scanme.sh", "info"))
print("2 clamp:", nuclei_scan("https://scanme.sh", "critical"))
print("3 empty url:", nuclei_scan("", "info"))