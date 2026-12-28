public struct Task: Equatable {
    public let id: Int
    public var title: String
    public var description: String
    public var isCompleted: Bool

    public init(id: Int, title: String, description: String, isCompleted: Bool = false) {
        self.id = id
        self.title = title
        self.description = description
        self.isCompleted = isCompleted
    }
}
