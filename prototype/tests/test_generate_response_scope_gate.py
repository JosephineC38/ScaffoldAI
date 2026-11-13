import architecture.two_pass_engine as tpe
import architecture.scope_check as scope_check
from architecture.scope_check import REDIRECT_MESSAGE
from architecture.two_pass_engine import generate_response


def test_generate_response_short_circuits_on_out_of_scope(monkeypatch):
  monkeypatch.setattr(tpe, "check_scope", lambda user_input, conversation_history, image_context="": False)

  def fail_if_called(*args, **kwargs):
    raise AssertionError("pass_one should not run when the scope gate rejects the turn")

  monkeypatch.setattr(tpe, "pass_one", fail_if_called)
  monkeypatch.setattr(tpe, "MODE_HANDLERS", {**tpe.MODE_HANDLERS, "Tutor": fail_if_called})
  pass_three_called = []
  monkeypatch.setattr(tpe, "pass_three", lambda *a, **k: pass_three_called.append(True))

  response_text, topic, diagnostics = generate_response("Explain psychrometrics to me.", [], "Tutor")

  assert response_text == REDIRECT_MESSAGE
  assert topic == "Out of Scope"
  assert diagnostics["classification"] == "OUT_OF_SCOPE"
  assert pass_three_called == []  # redirect is a fixed string, never routed through sanitization


def test_generate_response_calls_check_scope_on_every_turn(monkeypatch):
  calls = []

  def spy_check_scope(user_input, conversation_history, image_context=""):
    calls.append((user_input, len(conversation_history), image_context))
    return True  # in scope -- let the rest of the pipeline run normally

  monkeypatch.setattr(tpe, "check_scope", spy_check_scope)

  content = '{"topic": "Laws of Thermodynamics", "classification": "IPS", "reasoning_gap": "g", "misconception": null}'

  def fake_create(**kwargs):
    from tests.conftest import fake_openai_response
    return fake_openai_response(content, prompt_tokens=10, completion_tokens=5)

  monkeypatch.setattr(tpe.client.chat.completions, "create", fake_create)
  monkeypatch.setattr(tpe, "MODE_HANDLERS", {**tpe.MODE_HANDLERS, "Tutor": lambda *a, **k: ("stub", False)})

  history = [{"role": "user", "content": "prior turn"}, {"role": "assistant", "content": "prior reply"}]
  generate_response("A follow-up question", history, "Tutor")

  # confirms the gate runs per-turn (fed this turn's own history), not just on turn 1
  assert calls == [("A follow-up question", 2, "")]


def test_generate_response_runs_pass_one_when_in_scope(monkeypatch):
  monkeypatch.setattr(tpe, "check_scope", lambda user_input, conversation_history, image_context="": True)

  pass_one_calls = []

  def spy_pass_one(user_input, conversation_history):
    pass_one_calls.append(user_input)
    return "Laws of Thermodynamics", '{"classification": "IPS", "reasoning_gap": "g", "misconception": null}'

  monkeypatch.setattr(tpe, "pass_one", spy_pass_one)
  monkeypatch.setattr(tpe, "MODE_HANDLERS", {**tpe.MODE_HANDLERS, "Tutor": lambda *a, **k: ("stub response", False)})

  response_text, topic, diagnostics = generate_response("Why is dU = Q - W?", [], "Tutor")

  assert pass_one_calls == ["Why is dU = Q - W?"]
  assert response_text == "stub response"
  assert diagnostics["classification"] == "IPS"


def test_generate_response_passes_image_context_to_scope_check(monkeypatch):
  image_context = "A closed piston-cylinder diagram showing heat transfer and boundary work."
  scope_calls = []
  pass_one_calls = []

  monkeypatch.setattr(tpe, "_describe_uploaded_image", lambda uploaded_image: image_context)

  def spy_check_scope(user_input, conversation_history, received_image_context=""):
    scope_calls.append((user_input, received_image_context))
    return True

  def spy_pass_one(user_input, conversation_history):
    pass_one_calls.append(user_input)
    return "Closed Systems and the First Law", (
      '{"classification": "CONCEPTUAL", "reasoning_gap": null, "misconception": null}'
    )

  monkeypatch.setattr(tpe, "check_scope", spy_check_scope)
  monkeypatch.setattr(tpe, "pass_one", spy_pass_one)
  monkeypatch.setattr(tpe, "MODE_HANDLERS", {**tpe.MODE_HANDLERS, "Tutor": lambda *a, **k: ("stub response", False)})

  generate_response("I don't understand.", [], "Tutor", uploaded_image=object())

  assert scope_calls == [("I don't understand.", image_context)]
  assert pass_one_calls == [f"I don't understand.\n\nImage context: {image_context}"]


def test_scope_check_uses_image_context_to_identify_current_topic(monkeypatch):
  prompts = []

  def fake_create(**kwargs):
    prompts.append(kwargs["messages"][0]["content"])
    from tests.conftest import fake_openai_response
    return fake_openai_response('{"has_topic": true, "in_scope": true, "reasoning": "First Law diagram"}')

  monkeypatch.setattr(scope_check.client.chat.completions, "create", fake_create)

  image_context = "A closed piston-cylinder diagram showing heat transfer and boundary work."
  for user_input in ("I don't understand.", "How would you interpret the diagram?"):
    assert scope_check.check_scope(user_input, [], image_context)

  assert "current student message: I don't understand." in prompts[0]
  assert "current student message: How would you interpret the diagram?" in prompts[1]
  assert "image context (if any): A closed piston-cylinder diagram showing heat transfer and boundary work." in prompts[0]
  assert "image context (if any): A closed piston-cylinder diagram showing heat transfer and boundary work." in prompts[1]
  assert "A diagram about a covered thermodynamics topic is IN SCOPE" in prompts[0]
  assert "Do not mark the request as having no topic merely" in prompts[0]
