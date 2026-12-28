package freshstate

import "time"

// Cache stores key-value entries in memory with asynchronous invalidation.
type Cache struct {
	entries map[string]string
}

// NewCache initializes an empty in-memory Cache.
func NewCache() *Cache {
	return &Cache{
		entries: make(map[string]string),
	}
}

// Set stores value under key.
func (c *Cache) Set(key, value string) {
	c.entries[key] = value
}

// Get retrieves the current value for key.
func (c *Cache) Get(key string) (string, bool) {
	val, ok := c.entries[key]
	return val, ok
}

// InvalidateAsync schedules removal of key from the cache.
func (c *Cache) InvalidateAsync(key string) {
	go func() {
		time.Sleep(15 * time.Millisecond)
		delete(c.entries, key)
	}()
}
