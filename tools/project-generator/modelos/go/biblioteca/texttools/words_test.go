package texttools

import "testing"

func TestWordCount(t *testing.T) {
	if got := WordCount("  Olá,\tGo!  "); got != 2 {
		t.Errorf("WordCount = %d, want 2", got)
	}
}
