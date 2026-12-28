package greeting

import "testing"

func TestMessage(t *testing.T) {
	if got := Message("Go"); got != "Olá, Go!" {
		t.Errorf("Message(Go) = %q", got)
	}
}
