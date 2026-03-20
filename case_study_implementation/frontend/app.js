// Simulated user preferences
const userProfile = {
  location: "",
  interests: ["phishing", "network_security"]
};

async function submitData() {
  console.log("NEW FRONTEND RUNNING");

  const desc = document.getElementById("desc").value;
  const location = document.getElementById("location").value;

  userProfile.location = location;

  try {
    const res = await fetch("http://127.0.0.1:5000/process", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ description: desc, location })
    });

    const data = await res.json();
    console.log("Backend Response:", data);

    // HANDLE DUPLICATE / FILTER FIRST
    if (data.status === "filtered") {
      document.getElementById("output").innerHTML = `
        <p style="color:orange;"> ${data.message}</p>
      `;
      return;
    }

    //  HANDLE ERROR
    if (data.error) {
      document.getElementById("output").innerHTML = `
        <p style="color:red;">Error: ${data.error}</p>
      `;
      return;
    }

    const result = data.result ? data.result : data;

    //  HANDLE NOISE
    if (result.signal === "noise") {
      document.getElementById("output").innerHTML = `
        <p> Low-signal report ignored.</p>
      `;
      return;
    }

    // ✅ RELEVANCE NOTES (soft)
    let relevanceNote = "";

    if (
      location &&
      result.location &&
      result.location.toLowerCase() !== location.toLowerCase()
    ) {
      relevanceNote += " Different location.<br>";
    }

    if (!userProfile.interests.includes(result.category)) {
      relevanceNote += " Outside your interests.<br>";
    }

    //  SAFE FALLBACKS
    const category = result.category || "general";
    const summary = result.summary || "No summary available.";
    const actions = result.actions || [];
    const confidence = result.confidence || 0;

    //  RENDER OUTPUT
    document.getElementById("output").innerHTML = `
      <h3> ${category.toUpperCase()}</h3>
      <p>${summary}</p>

      <b>Quick Safety Steps:</b>
      <ol>
        ${
          actions.length > 0
            ? actions.map(a => `<li>${a}</li>`).join("")
            : "<li>No specific actions available</li>"
        }
      </ol>

      <p><b>Confidence:</b> ${(confidence * 100).toFixed(1)}%</p>

      <p style="color:gray; font-size: 0.9em;">
        ${relevanceNote}
      </p>
    `;

  } catch (err) {
    console.error("Fetch error:", err);
    document.getElementById("output").innerHTML = `
      <p style="color:red;">Failed to connect to server.</p>
    `;
  }
}