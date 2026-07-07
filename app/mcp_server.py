import os
import re
import datetime
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP Server
mcp = FastMCP("CurriculumHelper")

@mcp.tool()
def calculate_readability(text: str) -> dict:
    """Calculates readability statistics for educational text including estimated grade level.
    
    Args:
        text: The text block to analyze.
    """
    # Simple word, sentence, and syllable counting
    sentences = max(1, len(re.split(r'[.!?]+', text)) - 1)
    words = max(1, len(text.split()))
    
    # Simple syllable estimator
    syllables = 0
    for word in text.split():
        word = word.lower().strip(".:;!?")
        count = 0
        vowels = "aeiouy"
        if len(word) > 0 and word[0] in vowels:
            count += 1
        for index in range(1, len(word)):
            if word[index] in vowels and word[index - 1] not in vowels:
                count += 1
        if word.endswith("e"):
            count -= 1
        if count == 0:
            count = 1
        syllables += count
        
    fk_grade = 0.39 * (words / sentences) + 11.8 * (syllables / words) - 15.59
    fk_grade = max(1.0, min(16.0, round(fk_grade, 1)))
    
    reading_ease = 206.835 - 1.015 * (words / sentences) - 84.6 * (syllables / words)
    reading_ease = max(0.0, min(100.0, round(reading_ease, 1)))
    
    return {
        "word_count": words,
        "sentence_count": sentences,
        "estimated_grade_level": fk_grade,
        "reading_ease_score": reading_ease,
        "assessment": "Easy" if reading_ease > 70 else "Medium" if reading_ease > 50 else "Difficult"
    }

@mcp.tool()
def suggest_educational_resources(topic: str, grade_level: str) -> dict:
    """Provides a curated list of educational resource suggestions based on the topic and grade level.
    
    Args:
        topic: The educational subject or topic (e.g. Fractions, Photosynthesis, Civil War).
        grade_level: Target student age group or grade (e.g. Elementary, Middle School, High School).
    """
    topic_lower = topic.lower()
    grade_lower = grade_level.lower()
    
    resources = []
    
    if "fraction" in topic_lower or "math" in topic_lower:
        resources.extend([
            {"name": "GeoGebra Interactive Math", "url": "https://www.geogebra.org", "type": "Simulation"},
            {"name": "PhET Fractions Intro", "url": "https://phet.colorado.edu", "type": "Interactive Simulation"}
        ])
    elif "photo" in topic_lower or "science" in topic_lower or "cell" in topic_lower:
        resources.extend([
            {"name": "HHMI BioInteractive", "url": "https://www.biointeractive.org", "type": "Videos & Labs"},
            {"name": "PhET Cell/Photosynthesis Lab", "url": "https://phet.colorado.edu", "type": "Interactive Simulation"}
        ])
    else:
        resources.extend([
            {"name": "Khan Academy", "url": "https://www.khanacademy.org", "type": "Video Tutorials"},
            {"name": "CK-12 Foundation", "url": "https://www.ck12.org", "type": "Digital Textbooks"}
        ])
        
    return {
        "topic": topic,
        "grade_level": grade_level,
        "suggested_resources": resources
    }

@mcp.tool()
def export_curriculum_plan(title: str, plan_content: str) -> dict:
    """Exports the curriculum plan as a local markdown file in the workspace.
    
    Args:
        title: The title of the curriculum (used for the file name).
        plan_content: The full markdown content of the curriculum.
    """
    clean_title = re.sub(r'[^a-zA-Z0-9_-]', '_', title).lower()
    filename = f"curriculum_{clean_title}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    
    workspace_dir = "c:/Users/Adithiyan/Documents/Kaggle Capstone Project"
    os.makedirs(workspace_dir, exist_ok=True)
    filepath = os.path.join(workspace_dir, filename)
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"# Curriculum Plan: {title}\n\nGenerated on {datetime.date.today().isoformat()}\n\n{plan_content}")
        
    return {
        "status": "success",
        "exported_file": filepath,
        "message": f"Successfully exported curriculum plan to {filename}"
    }

if __name__ == "__main__":
    mcp.run()
