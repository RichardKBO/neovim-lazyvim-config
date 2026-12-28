package texttools

import "strings"

func WordCount(text string) int {
	return len(strings.Fields(text))
}
