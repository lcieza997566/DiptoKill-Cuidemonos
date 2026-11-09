package ar.com.diptokill.domain

/** Presentación que cuenta frascos (30 cc). El precio viene del servidor. */
data class PackOption(val id: String, val bottles: Int, val price: Int)

data class PackPlan(val items: Map<String, Int>, val bottles: Int, val totalPrice: Int)

object PackPlanner {
    /**
     * Combinación más barata de presentaciones que cubra AL MENOS [needed] frascos (programación dinámica).
     * Devuelve null si no hay presentaciones o [needed] <= 0.
     */
    fun cheapest(options: List<PackOption>, needed: Int): PackPlan? {
        val valid = options.filter { it.bottles > 0 && it.price > 0 }
        if (valid.isEmpty() || needed <= 0) return null
        val limit = needed + valid.maxOf { it.bottles }
        val cost = IntArray(limit + 1) { Int.MAX_VALUE }
        val choice = IntArray(limit + 1) { -1 }
        cost[0] = 0
        for (n in 1..limit) {
            for ((idx, o) in valid.withIndex()) {
                val prev = n - o.bottles
                if (prev >= 0 && cost[prev] != Int.MAX_VALUE && cost[prev] + o.price < cost[n]) {
                    cost[n] = cost[prev] + o.price
                    choice[n] = idx
                }
            }
        }
        val best = (needed..limit).filter { cost[it] != Int.MAX_VALUE }.minByOrNull { cost[it] * 1000 + it } ?: return null
        val items = linkedMapOf<String, Int>()
        var n = best
        while (n > 0) {
            val o = valid[choice[n]]
            items[o.id] = (items[o.id] ?: 0) + 1
            n -= o.bottles
        }
        return PackPlan(items, best, cost[best])
    }
}
