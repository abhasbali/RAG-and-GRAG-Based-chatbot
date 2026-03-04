import subprocess
import sys
import time
import pkg_resources

def check_dependencies():
    required = {'neo4j'}
    installed = {pkg.key for pkg in pkg_resources.working_set}
    missing = required - installed
    
    if missing:
        print("Installing missing dependencies...")
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', *missing])
        print("✓ Dependencies installed successfully")

def main():
    try:
        # Check and install dependencies
        check_dependencies()
        
        # Clear database
        print("\nClearing database...")
        subprocess.run([sys.executable, "clear_database.py"], check=True)
        
        # Wait a moment for Neo4j to process
        time.sleep(2)
        
        # Reload data
        print("\nReloading data...")
        subprocess.run([sys.executable, "load_to_neo4j.py", "lung_cancer_fixed.json"], check=True)
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Error during restart and reload: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()