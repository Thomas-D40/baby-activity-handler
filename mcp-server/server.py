from mcp.server.fastmcp import FastMCP
import httpx

# Initialize FastMCP server
# Port 8001 is used to avoid conflicts:
# - Backend API: 8000
# - MCP Server: 8001 (this server)
# - Agent Service: 8002
mcp = FastMCP("Baby Activity Tracker", port=8001)

API_URL = "http://localhost:8000"

@mcp.tool()
async def get_babies() -> str:
    """Get a list of all babies tracked in the system."""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_URL}/babies/")
            response.raise_for_status()
            babies = response.json()
            if not babies:
                return "No babies found."
            
            result = "Babies:\n"
            for baby in babies:
                result += f"- {baby['name']} (ID: {baby['id']})\n"
            return result
        except Exception as e:
            return f"Error fetching babies: {str(e)}"

@mcp.tool()
async def add_activity(baby_name: str, activity_type: str, details: str = "") -> str:
    """
    Record an activity for a baby.
    
    Args:
        baby_name: The name of the baby.
        activity_type: The type of activity (e.g., sleep, eat, diaper).
        details: Additional details about the activity.
    """
    async with httpx.AsyncClient() as client:
        # First, find the baby by name (simple lookup for now)
        # In a real app, we might want a search endpoint or cache
        try:
            response = await client.get(f"{API_URL}/babies/")
            babies = response.json()
            target_baby = next((b for b in babies if b["name"].lower() == baby_name.lower()), None)
            
            if not target_baby:
                # Option: Create baby if not exists? For now, just error.
                return f"Baby '{baby_name}' not found. Please create the baby first."
            
            # Create activity
            payload = {
                "type": activity_type,
                "details": details
            }
            response = await client.post(f"{API_URL}/babies/{target_baby['id']}/activities/", json=payload)
            response.raise_for_status()
            return f"Logged '{activity_type}' for {baby_name}."
            
        except Exception as e:
            return f"Error adding activity: {str(e)}"

if __name__ == "__main__":
    # Run with SSE transport on port 8001
    # This allows HTTP-based communication which is easier to debug than stdio
    # The agent-service will connect to http://localhost:8001/sse
    mcp.run(transport="sse")
