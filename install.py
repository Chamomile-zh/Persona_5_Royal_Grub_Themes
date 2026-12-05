import os
import shutil
import subprocess
import sys

characters = {
    0: "crow",
    1: "fox",
    2: "joker",
    3: "mona",
    4: "navi",
    5: "noar",
    6: "panther",
    7: "queen",
    8: "skull",
    9: "violet",
}

PWD = os.path.dirname(os.path.realpath(__file__))
PATH_THEME_SOURCE = os.path.join(PWD, "themes")
GRUB_DEFAULT_FILE = "/etc/default/grub"
GRUB_BACKUP_FILE = "/etc/default/grub.bak"


def detect_grub_paths():
    """Auto-detect the active grub.cfg path and its corresponding themes directory."""
    candidates = [
        "/boot/efi/grub/grub.cfg",
        "/efi/grub/grub.cfg",
        "/boot/grub/grub.cfg",
        "/boot/grub2/grub.cfg",
    ]
    for cfg in candidates:
        if os.path.isfile(cfg):
            grub_dir = os.path.dirname(cfg)
            return cfg, os.path.join(grub_dir, "themes")
    return "/boot/grub/grub.cfg", "/boot/grub/themes"


def check_input(inpt):
    if inpt.strip() in ["Y", "y", ""]:
        return True
    elif inpt.strip() in ["N", "n"]:
        return False
    else:
        print("Invalid input. Aborting...")
        sys.exit(1)


def regenerate_grub(grub_cfg_path):
    """Run grub-mkconfig to apply configuration changes."""
    mkconfig_bin = shutil.which("grub-mkconfig") or shutil.which("grub2-mkconfig")
    if mkconfig_bin:
        print(f"\nRun \033[41m{mkconfig_bin} -o {grub_cfg_path}\033[0m now to apply changes?")
        if check_input(input("[Y]/N: ")):
            print("\nGenerating GRUB configuration...")
            subprocess.run([mkconfig_bin, "-o", grub_cfg_path], check=True)
            print("\n\033[32mAll done! Reboot to apply changes.\033[0m")
            return

    print("\nPlease manually run:")
    print(f"\t\033[41msudo grub-mkconfig -o {grub_cfg_path}\033[0m")


def install_theme(grub_cfg_path, path_theme_target):
    """Install or switch the GRUB theme."""
    os.system("clear")
    print("Please choose a theme:")
    for k, v in characters.items():
        color = "\033[44m" if k % 2 == 0 else "\033[41m"
        print(f"\t{color}{k}. {v}\033[0m")

    theme = input("\nYou choose (input 0-9): ").strip()
    if theme not in [str(i) for i in range(len(characters))]:
        print("Invalid input. Aborting...")
        sys.exit(1)

    chosen_name = characters[int(theme)]
    os.system("clear")

    # 1. Copy theme files to the same-partition GRUB themes directory
    print(f"You chose \033[41m{chosen_name}\033[0m.")
    print(f"Copy theme files to \033[41m{path_theme_target}\033[0m? (Overwrites existing)")
    if check_input(input("[Y]/N: ")):
        src = os.path.join(PATH_THEME_SOURCE, chosen_name)
        dst = os.path.join(path_theme_target, chosen_name)
        if not os.path.isdir(src):
            print(f"\033[41mError: Source theme directory not found: {src}\033[0m")
            sys.exit(1)
        os.makedirs(path_theme_target, exist_ok=True)
        print(f"Copying {chosen_name} to {dst}...")
        shutil.copytree(src, dst, dirs_exist_ok=True)
        print("Done!")

    input("\nPress Enter to continue...")
    os.system("clear")

    # 2. Back up and update /etc/default/grub
    print(f"Edit \033[41m{GRUB_DEFAULT_FILE}\033[0m?")
    print(f"- Initial backup will be saved at {GRUB_BACKUP_FILE} (never overwritten once created).")
    if check_input(input("[Y]/N: ")):
        if not os.path.exists(GRUB_BACKUP_FILE):
            shutil.copyfile(GRUB_DEFAULT_FILE, GRUB_BACKUP_FILE)
            print(f"Created initial backup: {GRUB_BACKUP_FILE}")
        else:
            print(f"Backup already exists at {GRUB_BACKUP_FILE}, skipping overwrite.")

        theme_txt_path = os.path.join(path_theme_target, chosen_name, "theme.txt")
        new_theme_line = f'GRUB_THEME="{theme_txt_path}"\n'

        with open(GRUB_DEFAULT_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()

        theme_updated = False
        new_lines = []
        for line in lines:
            stripped = line.lstrip()
            # Uncomment and update an existing GRUB_THEME line
            if stripped.startswith(("GRUB_THEME=", "#GRUB_THEME=")):
                if not theme_updated:
                    new_lines.append(new_theme_line)
                    theme_updated = True
            # Disable console-only output so the graphical theme can render
            elif stripped.startswith("GRUB_TERMINAL_OUTPUT=console"):
                new_lines.append("#" + stripped)
            else:
                new_lines.append(line)

        # Append GRUB_THEME if it was not present in the file
        if not theme_updated:
            if new_lines and not new_lines[-1].endswith("\n"):
                new_lines[-1] += "\n"
            new_lines.append(new_theme_line)

        with open(GRUB_DEFAULT_FILE, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
        print(f"Updated {GRUB_DEFAULT_FILE} -> {new_theme_line.strip()}")

    input("\nPress Enter to continue...")
    os.system("clear")

    # 3. Regenerate GRUB configuration
    regenerate_grub(grub_cfg_path)


def uninstall_theme(grub_cfg_path, path_theme_target):
    """Uninstall installed themes and restore the default GRUB appearance."""
    os.system("clear")
    print("\033[41m=== Uninstall GRUB Theme ===\033[0m\n")

    # Scan both the active themes directory and common legacy paths
    search_dirs = list({path_theme_target, "/boot/grub/themes", "/boot/efi/grub/themes"})
    installed_paths = []
    for base_dir in search_dirs:
        if os.path.isdir(base_dir):
            for name in characters.values():
                candidate = os.path.join(base_dir, name)
                if os.path.isdir(candidate):
                    installed_paths.append(candidate)

    # 1. Remove installed theme directories
    if installed_paths:
        print("Found installed theme directories:")
        for p in installed_paths:
            print(f"  - {p}")
        print("\nRemove all listed theme directories?")
        if check_input(input("[Y]/N: ")):
            for p in installed_paths:
                shutil.rmtree(p)
                print(f"Removed: {p}")
    else:
        print("No installed Persona 5 theme directories found on disk.")

    input("\nPress Enter to continue...")
    os.system("clear")

    # 2. Restore /etc/default/grub (check /etc/default/grub.bak first, then legacy PWD backup)
    legacy_bak = os.path.join(PWD, "grub.bak")
    active_bak = GRUB_BACKUP_FILE if os.path.isfile(GRUB_BACKUP_FILE) else (legacy_bak if os.path.isfile(legacy_bak) else None)
    restored_from_bak = False

    if active_bak:
        print(f"Found initial backup at \033[32m{active_bak}\033[0m.")
        print(f"Restore {GRUB_DEFAULT_FILE} directly from this backup?")
        if check_input(input("[Y]/N: ")):
            shutil.copyfile(active_bak, GRUB_DEFAULT_FILE)
            print(f"Restored {GRUB_DEFAULT_FILE} from {active_bak}!")
            restored_from_bak = True

    if not restored_from_bak:
        print(f"Comment out GRUB_THEME in \033[41m{GRUB_DEFAULT_FILE}\033[0m?")
        if check_input(input("[Y]/N: ")):
            with open(GRUB_DEFAULT_FILE, "r", encoding="utf-8") as f:
                lines = f.readlines()

            new_lines = []
            for line in lines:
                stripped = line.lstrip()
                if stripped.startswith("GRUB_THEME="):
                    new_lines.append("#" + stripped)
                else:
                    new_lines.append(line)

            with open(GRUB_DEFAULT_FILE, "w", encoding="utf-8") as f:
                f.writelines(new_lines)
            print(f"Disabled GRUB_THEME in {GRUB_DEFAULT_FILE}.")

    input("\nPress Enter to continue...")
    os.system("clear")

    # 3. Regenerate GRUB configuration
    regenerate_grub(grub_cfg_path)


def main():
    # Enforce root privileges before modifying system paths
    if os.geteuid() != 0:
        print("\033[41mError: sudo / root privileges are required.\033[0m")
        print(f"Please run: sudo python3 {os.path.basename(__file__)}")
        sys.exit(1)

    grub_cfg_path, path_theme_target = detect_grub_paths()

    os.system("clear")
    print(f"- Detected GRUB config : \033[32m{grub_cfg_path}\033[0m")
    print(f"- Target themes folder : \033[32m{path_theme_target}\033[0m\n")

    print("Select an action:")
    print("\t\033[44m1. Install / Switch Theme\033[0m")
    print("\t\033[41m2. Uninstall Theme (Restore Default)\033[0m")
    print("\t0. Exit")

    choice = input("\nYour choice (0-2): ").strip()
    if choice == "1":
        install_theme(grub_cfg_path, path_theme_target)
    elif choice == "2":
        uninstall_theme(grub_cfg_path, path_theme_target)
    elif choice == "0":
        print("Exited.")
        sys.exit(0)
    else:
        print("Invalid input. Aborting...")
        sys.exit(1)


if __name__ == "__main__":
    main()
