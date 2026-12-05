
# Specialized agent for career-related requests.

from agents.base_agent import BaseAgent

# Import the shared memory search interface.
from services.shared_memory_service import (
    search_personal_memories,
    search_memory
)

# Import the shared local LLM service.
from services.answer_service import generate_agent_answer


class CareerAgent(BaseAgent):

    def __init__(self):
        super().__init__(
            name="Career Agent",
            description=(
                "An AI agent that helps with career development, "
                "employment history, project explanations, "
                "resume preparation and interview preparation."
            ),
            memory_type=None,
            category=None,
            relevance_threshold=1.25
        )

        # Map project keywords to their canonical memory project names.
        self.project_keywords = {
            "SIFY Invoice Automation": [
                "sify",
                "sify project",
                "invoice automation"
            ],
            "DataLens AI": [
                "datalens",
                "data lens"
            ],
            "KDAH Healthcare Claims TPA Automation": [
                "kdah",
                "tpa",
                "tpa document extractor",
                "healthcare claims"
            ]
        }

    def detect_project(self, user_request):
        """Identify whether the request refers to a known project."""

        request = user_request.lower()

        for project_name, keywords in self.project_keywords.items():
            if any(keyword in request for keyword in keywords):
                return project_name

        return None

    def collect_unique_memories(self, memories):
        """Remove test fixtures and duplicate memories."""

        unique_memories = {}

        for memory in memories:

            # Temporary test records must not enter the LLM context.
            if memory.get("source") == "test_fixture":
                continue

            memory_id = memory.get("memory_id")

            if memory_id:
                unique_memories[memory_id] = memory

        return list(unique_memories.values())


    def filter_project_evidence(self, memories):
        """
        Allow only classified project evidence into the LLM context.

        Personal memories such as employment history and general
        skills are preserved. Project memories must have a known
        project name and an approved evidence level.
        """

        allowed_evidence_levels = {
            "personal_contribution",
            "project_functionality"
        }

        valid_projects = set(self.project_keywords.keys())

        filtered_memories = []

        for memory in memories:

            # Never use temporary test records.
            if memory.get("source") == "test_fixture":
                continue

            # Apply strict evidence validation to project memories.
            if memory.get("memory_type") == "project":

                evidence_level = memory.get(
                    "evidence_level",
                    "unverified"
                )

                project_name = memory.get("project_name")

                # Reject unverified, planned or unknown evidence levels.
                if evidence_level not in allowed_evidence_levels:
                    continue

                # Reject memories without a recognized project.
                if project_name not in valid_projects:
                    continue

            filtered_memories.append(memory)

        return filtered_memories


    def build_career_context(self, memories):
        """
        Organize validated memories into clear career sections.

        Preserve evidence levels so the LLM can distinguish
        personal contributions from project-level functionality.
        """

        sections = {
            "EMPLOYMENT HISTORY": [],
            "GENERAL TECHNICAL SKILLS": [],
            "SIFY Invoice Automation": [],
            "DataLens AI": [],
            "KDAH Healthcare Claims TPA Automation": [],
            "OTHER CAREER INFORMATION": []
        }

        for memory in memories:

            memory_type = memory.get("memory_type", "unknown")
            category = memory.get("category", "unknown")
            project_name = memory.get("project_name")
            evidence_level = memory.get(
                "evidence_level",
                "unverified"
            )
            content = memory.get("content", "")

            # Organize personal employment information.
            if memory_type == "personal" and category == "employment":
                section_name = "EMPLOYMENT HISTORY"

            # Keep general skills separate from project technologies.
            elif memory_type == "personal" and category == "skills":
                section_name = "GENERAL TECHNICAL SKILLS"

            # Organize project memories under their canonical names.
            elif memory_type == "project" and project_name in sections:
                section_name = project_name

            else:
                section_name = "OTHER CAREER INFORMATION"

            sections[section_name].append({
                "memory_id": memory.get("memory_id", "unknown"),
                "category": category,
                "evidence_level": evidence_level,
                "content": content
            })

        context_parts = []

        for section_name, section_memories in sections.items():

            if not section_memories:
                continue

            context_parts.append(f"\n## {section_name}\n")

            for memory in section_memories:
                context_parts.append(
            f"""
                Memory ID: {memory["memory_id"]}
                Category: {memory["category"]}
                Evidence level: {memory["evidence_level"]}
                Content: {memory["content"]}
            """
            )

        return "\n".join(context_parts)


    def retrieve_general_career_memories(self, user_request):
        """Retrieve personal, skills and all project memories."""

        selected_memories = []

        # Retrieve employment and general career information.
        employment_memories = search_personal_memories(
            query=(
                "employment history companies job roles "
                "professional experience responsibilities dates"
            ),
            results_count=10
        )

        selected_memories.extend(employment_memories)

        # Retrieve technical skills and technologies.
        skills_memories = search_personal_memories(
            query=(
                "Python backend technical skills programming "
                "frameworks databases APIs and tools"
            ),
            results_count=10,
            category="skills"
        )

        selected_memories.extend(skills_memories)

        # Also retrieve relevant personal memories for the actual question.
        question_memories = search_personal_memories(
            query=user_request,
            results_count=5
        )

        selected_memories.extend(question_memories)

        # Retrieve project memories separately to ensure all projects
        # are represented in general career questions.
        project_search_query = (
            "project technical contributions responsibilities "
            "technologies implementation tools database integrations "
            "challenges and achievements"
        )

        for project_name in self.project_keywords:

            project_memories = search_memory(
                query=f"{project_name} {project_search_query}",
                results_count=15,
                memory_type="project",
                project_name=project_name,
                relevance_threshold=2.0
            )

            selected_memories.extend(project_memories)

        return self.collect_unique_memories(selected_memories)

    def process(self, user_request, conversation_history=None):
        """Retrieve relevant memories and generate a career-related answer."""

        # Retrieve common context and conversation history.
        context = self.get_context(
            user_request=user_request,
            conversation_history=conversation_history
        )

        # Identify whether the question mentions a specific project.
        project_name = self.detect_project(user_request)

        if project_name:

            # Specific project question: retrieve only that project.
            selected_memories = search_memory(
                query=user_request,
                results_count=10,
                memory_type="project",
                project_name=project_name,
                relevance_threshold=1.75
            )

            selected_memories = self.collect_unique_memories(
                selected_memories
            )

        else:

            # General career question: retrieve personal information,
            # technical skills and memories from all three projects.
            selected_memories = self.retrieve_general_career_memories(
                user_request
            )

                # Remove unsupported project memories before LLM generation.
        selected_memories = self.filter_project_evidence(
            selected_memories
        )

                # Pass validated memories to the answer service.
        context["relevant_memories"] = selected_memories

        # Build organized career context for the LLM.
        context["career_context"] = self.build_career_context(
            selected_memories
        )

        # Generate the answer using the existing local Qwen3 model.
        result = generate_agent_answer(
            agent_name=self.name,
            agent_description=self.description,
            user_request=user_request,
            context=context,
            instructions="""
            Help the user with career development and professional growth.

            YOUR RESPONSIBILITIES:

            1. Explain employment history accurately.
            2. Explain actual project contributions.
            3. Prepare technical and HR interview answers.
            4. Analyze job descriptions against actual skills.
            5. Identify relevant skill gaps and learning priorities.

            PROJECT RETRIEVAL RULES:

            1. When a specific project is requested, use only memories
               retrieved for that project.
            2. For general career questions, use relevant personal,
               employment, skills and project memories.
            3. Keep SIFY, DataLens and KDAH contributions separate.
            4. KDAH and TPA Document Extractor refer to the same project.
            5. Do not attribute one project's technologies or work
               to another project.
            6. Do not assume the user personally implemented every
               feature mentioned in a project memory.

            FACTUAL ACCURACY RULES:

            1. Never invent skills, technologies or experience.
            2. Use retrieved memories as the primary factual source.
            3. Do not present test fixture information as verified facts.
            4. Distinguish professional experience from learning
               and personal experimentation.
            5. Never invent employment dates, responsibilities or metrics.
            6. Do not confuse planned architecture with implemented work.
            7. Distinguish the user's contribution from the team's work.
            8. If information is missing, clearly mention that.
            9. Never claim production deployment or live usage unless
               retrieved memories explicitly confirm it.
            10. Do not treat memory relevance scores as proof of accuracy.
            11. Having a skill listed does not automatically prove
                professional project experience with that skill.

            INTERVIEW ANSWER STYLE:

            1. Use simple, natural and professional English.
            2. Make answers sound like a real developer explaining
               their own work.
            3. Avoid unnecessarily complicated terminology.
            4. Include technical details and examples when relevant.
            5. Prefer structured and easy-to-understand answers.
            """
        )

        return {
            "agent": self.name,
            "task": user_request,
            "project": project_name,
            "answer": result["answer"],
            "sources": result["sources"],
            "status": "completed"
        }


# Create a reusable Career Agent instance.
career_agent = CareerAgent()
